// Runs the ReShade FX compiler's Direct3D 11 bytecode on the WARP device.
#include <d3d11.h>
#include <d3d11shader.h>
#include <d3dcompiler.h>
#include <wrl/client.h>

#include <algorithm>
#include <array>
#include <cmath>
#include <cstring>
#include <fstream>
#include <initializer_list>
#include <iostream>
#include <iterator>
#include <regex>
#include <stdexcept>
#include <string>
#include <vector>

using Microsoft::WRL::ComPtr;

namespace {
constexpr UINT width = 32, height = 16, cx = width / 2, cy = height / 2;
using Pixel = std::array<float, 4>;
using Image = std::array<Pixel, width * height>;
struct Control { const char *name; float value; };

void require(bool condition, const char *message)
{
    if (!condition)
        throw std::runtime_error(message);
}

std::string read_file(const char *path)
{
    std::ifstream stream(path, std::ios::binary);
    require(bool(stream), path);
    return {std::istreambuf_iterator<char>(stream), std::istreambuf_iterator<char>()};
}

Pixel rgb(float red, float green, float blue) { return {red, green, blue, 1.0f}; }

Image solid(Pixel color)
{
    Image result;
    result.fill(color);
    return result;
}

bool close_rgb(const Pixel &a, const Pixel &b, float tolerance = 0.0f)
{
    if (tolerance == 0.0f)
        return std::memcmp(a.data(), b.data(), 3 * sizeof(float)) == 0;
    for (size_t i = 0; i < 3; ++i)
        if (!(std::abs(a[i] - b[i]) <= tolerance))
            return false;
    return true;
}

class Fixture {
public:
    Fixture(const std::string &vertex, const std::string &pixel, const std::string &source)
    {
        require(SUCCEEDED(D3D11CreateDevice(nullptr, D3D_DRIVER_TYPE_WARP, nullptr, 0,
            nullptr, 0, D3D11_SDK_VERSION, &device, nullptr, &context)), "create WARP device");
        require(SUCCEEDED(device->CreateVertexShader(vertex.data(), vertex.size(), nullptr, &vs)),
            "create vertex shader");
        require(SUCCEEDED(device->CreatePixelShader(pixel.data(), pixel.size(), nullptr, &ps)),
            "create pixel shader");
        require(SUCCEEDED(D3DReflect(pixel.data(), pixel.size(),
            IID_PPV_ARGS(reflection.GetAddressOf()))), "reflect pixel shader");

        D3D11_SHADER_INPUT_BIND_DESC binding{};
        require(SUCCEEDED(reflection->GetResourceBindingDescByName("_Globals", &binding)),
            "find constant buffer binding");
        constant_slot = binding.BindPoint;
        layout = reflection->GetConstantBufferByName("_Globals");
        D3D11_SHADER_BUFFER_DESC layout_desc{};
        require(SUCCEEDED(layout->GetDesc(&layout_desc)), "reflect buffer layout");
        defaults.resize((layout_desc.Size + 15) & ~15u);
        const std::regex declaration(
            R"(uniform\s+(?:float|int)\s+OCCULT_RM_67_(\w+)\s*<[^>]*>\s*=\s*([-\d.]+)\s*;)");
        size_t controls = 0;
        for (auto it = std::sregex_iterator(source.begin(), source.end(), declaration);
             it != std::sregex_iterator(); ++it) {
            set(defaults, (*it)[1].str(), std::stof((*it)[2].str()));
            ++controls;
        }
        size_t reflected_controls = 0;
        for (UINT i = 0; i < layout_desc.Variables; ++i) {
            D3D11_SHADER_VARIABLE_DESC variable{};
            require(SUCCEEDED(layout->GetVariableByIndex(i)->GetDesc(&variable)), "reflect uniform");
            if (std::string(variable.Name).rfind("V__OCCULT_RM_67_", 0) == 0)
                ++reflected_controls;
        }
        require(controls != 0 && controls == reflected_controls, "read all Lazara uniform defaults");
        D3D11_BUFFER_DESC buffer_desc{};
        buffer_desc.ByteWidth = static_cast<UINT>(defaults.size());
        buffer_desc.Usage = D3D11_USAGE_DEFAULT;
        buffer_desc.BindFlags = D3D11_BIND_CONSTANT_BUFFER;
        require(SUCCEEDED(device->CreateBuffer(&buffer_desc, nullptr, &constants)), "create constants");

        D3D11_SHADER_DESC shader_desc{};
        require(SUCCEEDED(reflection->GetDesc(&shader_desc)), "reflect stage resources");
        UINT texture_count = 0, sampler_count = 0;
        for (UINT i = 0; i < shader_desc.BoundResources; ++i) {
            require(SUCCEEDED(reflection->GetResourceBindingDesc(i, &binding)), "reflect binding");
            if (binding.Type == D3D_SIT_TEXTURE) {
                texture_slot = binding.BindPoint;
                ++texture_count;
            }
            if (binding.Type == D3D_SIT_SAMPLER) {
                sampler_slot = binding.BindPoint;
                ++sampler_count;
            }
        }
        require(texture_count == 1 && sampler_count == 1, "expect one color input and sampler");

        D3D11_SAMPLER_DESC sample_desc{};
        sample_desc.Filter = D3D11_FILTER_MIN_MAG_LINEAR_MIP_POINT;
        sample_desc.AddressU = sample_desc.AddressV = sample_desc.AddressW = D3D11_TEXTURE_ADDRESS_CLAMP;
        sample_desc.ComparisonFunc = D3D11_COMPARISON_NEVER;
        sample_desc.MaxLOD = D3D11_FLOAT32_MAX;
        require(SUCCEEDED(device->CreateSamplerState(&sample_desc, &sampler)), "create sampler");

        D3D11_TEXTURE2D_DESC tex{};
        tex.Width = width;
        tex.Height = height;
        tex.MipLevels = tex.ArraySize = tex.SampleDesc.Count = 1;
        tex.Format = DXGI_FORMAT_R32G32B32A32_FLOAT;
        tex.BindFlags = D3D11_BIND_RENDER_TARGET;
        require(SUCCEEDED(device->CreateTexture2D(&tex, nullptr, &target)), "create target");
        require(SUCCEEDED(device->CreateRenderTargetView(target.Get(), nullptr, &rtv)), "create target view");
        tex.BindFlags = 0;
        tex.Usage = D3D11_USAGE_STAGING;
        tex.CPUAccessFlags = D3D11_CPU_ACCESS_READ;
        require(SUCCEEDED(device->CreateTexture2D(&tex, nullptr, &readback)), "create readback");
        tex.Usage = D3D11_USAGE_DEFAULT;
        tex.BindFlags = D3D11_BIND_SHADER_RESOURCE;
        tex.CPUAccessFlags = 0;
        require(SUCCEEDED(device->CreateTexture2D(&tex, nullptr, &input)), "create frame");
        require(SUCCEEDED(device->CreateShaderResourceView(input.Get(), nullptr, &srv)), "create frame view");

        const D3D11_VIEWPORT viewport{0, 0, float(width), float(height), 0, 1};
        D3D11_RASTERIZER_DESC rasterizer_desc{};
        rasterizer_desc.FillMode = D3D11_FILL_SOLID;
        rasterizer_desc.CullMode = D3D11_CULL_NONE;
        rasterizer_desc.DepthClipEnable = TRUE;
        ComPtr<ID3D11RasterizerState> rasterizer;
        require(SUCCEEDED(device->CreateRasterizerState(&rasterizer_desc, &rasterizer)),
            "create rasterizer state");
        context->RSSetState(rasterizer.Get());
        context->RSSetViewports(1, &viewport);
        context->IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
        context->VSSetShader(vs.Get(), nullptr, 0);
        context->PSSetShader(ps.Get(), nullptr, 0);
        context->PSSetConstantBuffers(constant_slot, 1, constants.GetAddressOf());
        context->PSSetSamplers(sampler_slot, 1, sampler.GetAddressOf());
        context->PSSetShaderResources(texture_slot, 1, srv.GetAddressOf());
        context->OMSetRenderTargets(1, rtv.GetAddressOf(), nullptr);
    }

    Pixel render(const Image &image, std::initializer_list<Control> controls = {})
    {
        auto data = defaults;
        for (const auto &[name, value] : controls)
            set(data, name, value);
        context->UpdateSubresource(constants.Get(), 0, nullptr, data.data(), 0, 0);
        context->UpdateSubresource(input.Get(), 0, nullptr, image.data(), width * sizeof(Pixel), 0);
        const Pixel clear{0, 0, 0, 0};
        context->ClearRenderTargetView(rtv.Get(), clear.data());
        context->Draw(3, 0);
        context->CopyResource(readback.Get(), target.Get());
        D3D11_MAPPED_SUBRESOURCE mapped{};
        require(SUCCEEDED(context->Map(readback.Get(), 0, D3D11_MAP_READ, 0, &mapped)), "read frame");
        Pixel pixel;
        const auto *row = static_cast<const char *>(mapped.pData) + cy * mapped.RowPitch;
        std::memcpy(pixel.data(), row + cx * sizeof(Pixel), sizeof(Pixel));
        context->Unmap(readback.Get(), 0);
        require(pixel[3] == 1.0f, "fixture pixel was not drawn");
        return pixel;
    }

private:
    void set(std::vector<char> &data, const std::string &name, float value)
    {
        const auto qualified = "V__OCCULT_RM_67_" + name;
        auto *var = layout->GetVariableByName(qualified.c_str());
        D3D11_SHADER_VARIABLE_DESC variable{};
        D3D11_SHADER_TYPE_DESC type{};
        require(SUCCEEDED(var->GetDesc(&variable)) &&
            SUCCEEDED(var->GetType()->GetDesc(&type)) && variable.Size == 4, qualified.c_str());
        if (type.Type == D3D_SVT_INT) {
            const int integer = static_cast<int>(value);
            std::memcpy(data.data() + variable.StartOffset, &integer, sizeof(integer));
        } else {
            require(type.Type == D3D_SVT_FLOAT, "float uniform");
            std::memcpy(data.data() + variable.StartOffset, &value, sizeof(value));
        }
    }

    ComPtr<ID3D11Device> device;
    ComPtr<ID3D11DeviceContext> context;
    ComPtr<ID3D11ShaderReflection> reflection;
    ID3D11ShaderReflectionConstantBuffer *layout = nullptr;
    ComPtr<ID3D11VertexShader> vs;
    ComPtr<ID3D11PixelShader> ps;
    ComPtr<ID3D11Texture2D> input, target, readback;
    ComPtr<ID3D11ShaderResourceView> srv;
    ComPtr<ID3D11RenderTargetView> rtv;
    ComPtr<ID3D11Buffer> constants;
    ComPtr<ID3D11SamplerState> sampler;
    std::vector<char> defaults;
    UINT texture_slot = 0, sampler_slot = 0, constant_slot = 0;
};
}

int main(int argc, char **argv)
try {
    require(argc == 4, "usage: test_lazara_d3d11 <vertex.cso> <pixel.cso> <OCCULT_lazara.fx>");
    Fixture fixture(read_file(argv[1]), read_file(argv[2]), read_file(argv[3]));
    for (float mode : {0.0f, 1.0f}) {
        for (float endpoint : {0.0f, 1.0f}) {
            auto input = rgb(endpoint, endpoint, endpoint);
            require(close_rgb(fixture.render(solid(input), {{"InvertColorRecovery", mode},
                {"OutputDither", 1}}), input), "sampled black or white changed");
        }
        auto colored = rgb(0.63f, 0.32f, 0.1f);
        require(close_rgb(fixture.render(solid(colored), {{"InvertColorRecovery", mode},
            {"ColorStrength", 0}, {"OutputDither", 1}}), colored), "zero strength changed RGB");
        auto pure = rgb(7.0f / 255.0f, 0, 0);
        require(close_rgb(fixture.render(solid(pure), {{"InvertColorRecovery", mode},
            {"PureColorProtectPercent", 100}, {"OutputDither", 1}}), pure), "100% pure RGB changed");
    }
    for (float gray : {0.10f, 0.25f, 0.50f, 0.75f, 0.90f}) {
        const auto pixel = fixture.render(solid(rgb(gray, gray, gray)),
            {{"Warmth", 1}, {"OutputDither", 1}});
        require(pixel[0] == pixel[1] && pixel[1] == pixel[2], "neutral axis changed");
    }
    std::cout << "PASS exact endpoints, zero strength, full purity and neutral axis\n";

    struct Feather {
        const char *threshold, *width;
        float percent;
        Pixel midpoint, protected_color;
    };
    const Feather cases[] = {
        {"PureColorProtectPercent", "PureColorFeatherPercent", 80, rgb(1, .25f, .25f), rgb(1, .1f, .1f)},
        {"ColorVarianceProtectPercent", "ColorVarianceFeatherPercent", 20, rgb(1, .75f, .75f), rgb(1, .9f, .9f)},
        {"DarkProtectRangePercent", "DarkFeatherPercent", 10, rgb(.15f, .15f, .15f), rgb(.05f, .05f, .05f)},
        {"LightProtectRangePercent", "LightFeatherPercent", 10, rgb(.85f, .85f, .85f), rgb(.95f, .95f, .95f)},
    };
    for (const auto &test : cases) {
        auto image = solid(test.midpoint);
        const auto plain = fixture.render(image);
        require(!close_rgb(plain, test.midpoint, 0.00001f), "fixture needs nonzero baseline effect");
        const auto feather = fixture.render(image, {{test.threshold, test.percent}, {test.width, 10}});
        const auto mask = fixture.render(image, {{test.threshold, test.percent}, {test.width, 10}, {"View", 14}});
        require(close_rgb(mask, rgb(.5f, .5f, .5f), .000002f), "combined mask midpoint");
        const auto plain_dither = fixture.render(image, {{"OutputDither", 1}});
        const auto feather_dither = fixture.render(image, {{test.threshold, test.percent},
            {test.width, 10}, {"OutputDither", 1}});
        bool dither_observed = false;
        for (size_t channel = 0; channel < 3; ++channel) {
            require(std::abs(feather[channel] - (test.midpoint[channel] + plain[channel]) * .5f)
                <= .000002f, "midpoint effect authority");
            if (plain_dither[channel] > .001f && plain_dither[channel] < .999f) {
                const float unprotected_delta = plain_dither[channel] - plain[channel];
                dither_observed |= std::abs(unprotected_delta) > .000002f;
                require(std::abs((feather_dither[channel] - feather[channel])
                    - unprotected_delta * .5f) <= .000002f,
                    "midpoint dither authority");
            }
        }
        require(dither_observed, "fixture needs nonzero baseline dither");
        const auto full = fixture.render(solid(test.protected_color),
            {{test.threshold, test.percent}, {test.width, 10}, {"OutputDither", 1}});
        require(close_rgb(full, test.protected_color), "fully protected RGB changed");
        std::cout << "PASS " << test.threshold << " midpoint, dither and full protection\n";
    }

    auto neighborhood = solid(rgb(.45f, .39f, .35f));
    const std::array<Pixel, 4> candidates = {
        rgb(.58f, .32f, .3f), rgb(.36f, .42f, .38f), rgb(.5f, .4f, .32f), rgb(.47f, .34f, .33f)};
    const std::array<size_t, 4> offsets = {
        cy * width + cx - 1, cy * width + cx + 1, (cy - 1) * width + cx, (cy + 1) * width + cx};
    std::array<int, 4> order = {0, 1, 2, 3};
    Pixel first{};
    int permutations = 0;
    do {
        for (size_t index = 0; index < order.size(); ++index)
            neighborhood[offsets[index]] = candidates[order[index]];
        const auto palette = fixture.render(neighborhood, {{"View", 6}});
        if (permutations == 0)
            first = palette;
        require(close_rgb(first, palette, .000002f), "local palette changed with sample ordering");
        ++permutations;
    } while (std::next_permutation(order.begin(), order.end()));
    require(permutations == 24 && !close_rgb(first, rgb(.45f, .39f, .35f), .00001f),
        "nontrivial palette fixture");
    std::cout << "PASS palette across 24 permutations\n";
    return 0;
} catch (const std::exception &error) {
    std::cerr << "FAIL " << error.what() << '\n';
    return 1;
}

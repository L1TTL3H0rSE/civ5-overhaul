#include "render.h"
namespace c3 {
static void checked(HRESULT value, const char *operation) { require(SUCCEEDED(value), operation); }
// Float offscreen target observes the same submitted shader/blend before UNORM conversion.
J c4sGpuProbe(Renderer &r, const J &in, const Texture *resource) {
    if (in.has("check_active_progress")) {
        ID3D11PixelShader *shader=NULL; ID3D11BlendState *blend=NULL; ID3D11SamplerState *sampler=NULL;
        r.context->PSGetShader(&shader,NULL,NULL); r.context->OMGetBlendState(&blend,NULL,NULL);
        r.context->PSGetSamplers(0,1,&sampler);
        bool smooth=in["check_active_progress"].boolean();
        bool matches=shader==(smooth?r.ps:r.pointPs) && blend==r.screenBlend && sampler==(smooth?r.sampler:r.wrapSampler);
        if(shader) shader->Release();if(blend) blend->Release();if(sampler) sampler->Release();
        // The fixture VFS dies after this vector; do not retain resources keyed by its addresses.
        for(auto i=r.textures.begin();i!=r.textures.end();++i) if(i->second) i->second->Release();
        r.textures.clear();r.uploadedMips.clear();
        require(matches,"actual TextureBar shader/sampler/blend dispatch differs"); return J(true);
    }
    if (in.has("resource_kind")) {
        D3D11_SAMPLER_DESC d; r.wrapSampler->GetDesc(&d);
        require(d.Filter == D3D11_FILTER_MIN_MAG_MIP_POINT && d.AddressU == D3D11_TEXTURE_ADDRESS_WRAP &&
            d.AddressV == D3D11_TEXTURE_ADDRESS_WRAP && d.AddressW == D3D11_TEXTURE_ADDRESS_WRAP, "progress sampler descriptor");
        J out = J::object(); out["primary_sampler"] = parseJson("{\"filter\":\"MIN_MAG_MIP_POINT\",\"address_u\":\"WRAP\",\"address_v\":\"WRAP\",\"address_w\":\"WRAP\"}");
        out["secondary_sampler_same"] = true; out["packed_index_sampler_same"] = true;
        out["effective_owner_sampling"] = "select by dispatch/profile under rules18-22; owner frame not observed";
        return out;
    }
    bool coordinate = in.has("uv");
    Texture texture; texture.w = coordinate ? (unsigned)in["logical_extent"][0].num() : 1;
    texture.h = coordinate ? (unsigned)in["logical_extent"][1].num() : 1;
    if(resource) texture=*resource;
    std::vector<float> pixels(texture.w*texture.h*4, 1);
    const J &sample = in.has("source_shader_rgba") ? in["source_shader_rgba"] : in["selected_sample_rgba"];
    for (unsigned y = 0; y < texture.h; ++y) for (unsigned x = 0; x < texture.w; ++x)
        for (int c = 0; c < 4; ++c) pixels[4*(y*texture.w+x)+c] = coordinate ?
            (c == 0 ? (float)x : c == 1 ? (float)y : 1.f) : sample.type == J::Array ? (float)sample[c].num() : 1.f;
    D3D11_TEXTURE2D_DESC d = {};
    d.Width = texture.w; d.Height = texture.h; d.MipLevels = d.ArraySize = 1;
    d.Format = DXGI_FORMAT_R32G32B32A32_FLOAT; d.SampleDesc.Count = 1;
    d.Usage = D3D11_USAGE_IMMUTABLE; d.BindFlags = D3D11_BIND_SHADER_RESOURCE;
    D3D11_SUBRESOURCE_DATA data = {&pixels[0], texture.w*16, 0};
    ID3D11Texture2D *source = NULL, *output = NULL, *staging = NULL;
    ID3D11ShaderResourceView *view = NULL; ID3D11RenderTargetView *target = NULL;
    if(!resource) {
        checked(r.device->CreateTexture2D(&d, &data, &source), "C4s float sample texture");
        checked(r.device->CreateShaderResourceView(source, NULL, &view), "C4s float sample SRV");
        source->Release();
    }
    d.Width = d.Height = 1; d.Usage = D3D11_USAGE_DEFAULT; d.BindFlags = D3D11_BIND_RENDER_TARGET;
    checked(r.device->CreateTexture2D(&d, NULL, &output), "C4s float output");
    checked(r.device->CreateRenderTargetView(output, NULL, &target), "C4s float RTV");
    d.Usage = D3D11_USAGE_STAGING; d.BindFlags = 0; d.CPUAccessFlags = D3D11_CPU_ACCESS_READ;
    checked(r.device->CreateTexture2D(&d, NULL, &staging), "C4s float readback");
    r.begin(); r.context->OMSetRenderTargets(1, &target, NULL);
    D3D11_VIEWPORT viewport = {0,0,1,1,0,1}; r.context->RSSetViewports(1, &viewport);
    float clear[4] = {0,0,0,0};
    if (in["destination_rgba"].type == J::Array) for (int i = 0; i < 4; ++i) clear[i] = (float)in["destination_rgba"][i].num();
    r.context->ClearRenderTargetView(target, clear);
    if(!resource) r.textures[&texture] = view;
    Color tint; const J &color = in.has("box_rgba") ? in["box_rgba"] : in["piece_tint"];
    if (color.type == J::Array) tint = Color(color[0].num(),color[1].num(),color[2].num(),color[3].num());
    tint.a = (float)((float)tint.a * (float)in["submitted_branch_opacity"].num(1));
    Rect uv = coordinate ? Rect(in["uv"][0].num(),in["uv"][1].num(),0,0) : Rect(0,0,1,1);
    bool blend = in.has("destination_rgba") && !in["shader_only"].boolean();
    SpritePipeline pipeline = in.has("box_rgba") ? ProgressColor : ProgressPoint;
    if(in["mip_smooth"].boolean()) pipeline=ProgressSmooth;
    r.sprite(texture, Rect(0,0,r.width/r.scale,r.height/r.scale), uv, tint,
        Rect(0,0,r.width/r.scale,r.height/r.scale), pipeline, true, blend);
    r.context->CopyResource(staging, output);
    D3D11_MAPPED_SUBRESOURCE mapped;
    checked(r.context->Map(staging,0,D3D11_MAP_READ,0,&mapped), "C4s float mapping");
    const float *rgba = (const float *)mapped.pData;
    J actual = numbers(rgba[0],rgba[1],rgba[2],rgba[3]);
    r.context->Unmap(staging,0);
    r.context->OMSetRenderTargets(1,&r.target,NULL);
    r.textures[&texture]->Release();r.textures.erase(&texture);r.uploadedMips.erase(&texture);
    staging->Release(); target->Release(); output->Release();
    return actual;
}
}

#pragma once
#include "lua_host.h"
namespace c3 {
J svArtLookup(Database &db, const std::string &category, const J &key);
std::string svReliefArt(const std::string &relief, const std::string &terrain);
J svMipPlan(unsigned width, unsigned height, unsigned mips, bool hd);
J svArtVector(Vfs &vfs, LuaHost &lua, const J &input);
class SvArt {
    Vfs &vfs;
    J envelope;
    std::set<std::string> containers;
    std::map<std::string,std::vector<Texture>> textures;
  public:
    J reads, qualifications;
    explicit SvArt(Vfs &v);
    void qualify(const J &coreRow, const std::string &category);
    Texture &texture(const std::string &name, bool hd);
    const std::vector<Texture> &mips(const std::string &name, bool hd);
    double textureBytes() const; // C5w: decoded strategic textures kept
};
}

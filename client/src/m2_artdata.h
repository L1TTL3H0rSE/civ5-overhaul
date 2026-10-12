#pragma once
#include "common.h"
namespace c3 {
double artScale(const J &value, double multiplier = 1);
int artEra(const std::string &value);
int artState(const std::string &value);
J artMemberGroups(const J &memberTypes, const J &links, double multiplier);
J artWonderIndices(const J &files);
J deriveArtRegistry(const J &data, const J &parameters);
J artRegistryProjection(const J &registry);
}

#pragma once
#include "common.h"
namespace c3 {
struct Node;
const J &nativeSurface();
const J &nativeEntry(const std::string &name);
const J &nativeControlEntry(const Node *node, const std::string &method);
std::string nativeControlType(const Node *node);
}

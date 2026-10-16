#pragma once
#include <map>
#include <string>
#include <vector>

struct PrivateSaveHeader {
    unsigned layout,turn,player;
    unsigned __int64 bytes,modifiedFiletime;
    bool original,metadataPresent;
    std::string sha256,description;
    std::map<std::string,std::string> fields,metadata;
    PrivateSaveHeader() : layout(0),turn(0),player(0),bytes(0),modifiedFiletime(0),original(false),metadataPresent(false) {}
};
bool readPrivateSaveHeader(const char*,PrivateSaveHeader&,std::string&);
bool writePrivateSaveMetadata(const char*,const char*,const std::map<std::string,std::string>&,std::string&);
bool importPrivateSaveCopy(const char*,const char*,PrivateSaveHeader&,std::string&);
bool privateSaveMatchesCurrent(const PrivateSaveHeader&,const char*,const char*,const char*,std::string&);
bool capturePrivateSaveJournals(const char*,const char*,std::map<std::string,std::string>&,std::string&);
bool restorePrivateSaveJournals(const char*,const PrivateSaveHeader&,const char*,std::string&);
bool privateJournalOutputIsFresh(const char*,std::string&);
bool readPrivateRefundHistory(const char*,const PrivateSaveHeader&,std::vector<std::string>&,std::string&);

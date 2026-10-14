#pragma once

// Read only the caller's copied profile. No registry, menu cache or implicit default.
static std::string tutorialTrim(const std::string& value) {
    size_t a=value.find_first_not_of(" \t\r"), b=value.find_last_not_of(" \t\r");
    return a==std::string::npos ? std::string() : value.substr(a,b-a+1);
}
static int readTutorialSettings(const char* path) {
    if(!path || !*path) throw std::runtime_error("tutorial settings copy path is required");
    std::ifstream file(path,std::ios::binary);
    if(!file.good()) throw std::runtime_error("cannot open tutorial settings copy");
    bool section=false, found=false; int level=0; size_t size=0; std::string line;
    while(std::getline(file,line)) {
        size+=line.size()+1;
        if(size>1024*1024 || line.find('\0')!=std::string::npos)
            throw std::runtime_error("invalid tutorial settings text");
        line=tutorialTrim(line);
        if(line.empty() || line[0]==';' || line[0]=='#') continue;
        if(line[0]=='[') { section=line=="[TutorialSettings]"; continue; }
        size_t equal=line.find('=');
        if(!section || equal==std::string::npos || tutorialTrim(line.substr(0,equal))!="TutorialLevel") continue;
        if(found) throw std::runtime_error("duplicate TutorialSettings.TutorialLevel");
        std::string value=tutorialTrim(line.substr(equal+1));
        std::istringstream integer(value); long long parsed; char extra;
        if(!(integer>>parsed) || (integer>>extra) || parsed<INT_MIN || parsed>INT_MAX)
            throw std::runtime_error("TutorialSettings.TutorialLevel must be an int32");
        level=(int)parsed; found=true;
    }
    if(file.bad() || !found) throw std::runtime_error("TutorialSettings.TutorialLevel unavailable");
    return level;
}

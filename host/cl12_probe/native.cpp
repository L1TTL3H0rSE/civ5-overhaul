// Open-engine qualification only: serialized turn flags, no scheduler mutation.
extern "C" __declspec(dllexport) const char* Civ5CL12ResumeRead() {
    const char* enabled=getenv("CIV5_CL12_READ_LAB");
    if(!enabled || strcmp(enabled,"1")) return NULL;
    const CvPlayer& p=GET_PLAYER(GC.getGame().getActivePlayer());
    static std::string value;
    std::ostringstream out;
    out << "{\"turn\":" << GC.getGame().getGameTurn()
        << ",\"human_active\":" << (p.isTurnActive()?"true":"false")
        << ",\"end_turn\":" << (p.isEndTurn()?"true":"false")
        << ",\"auto_moves\":" << (p.isAutoMoves()?"true":"false")
        << ",\"processed_auto_moves\":" << (p.hasProcessedAutoMoves()?"true":"false") << '}';
    value=out.str();return value.c_str();
}

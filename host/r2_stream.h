// R2 snapshot serialization: public FDataStream layout and VP's WriteBasicEnum<int> convention.
FDataStream::FDataStream() : m_bEnableCB(false), m_eEndianness(FEndian::ENDIAN_LITTLE), m_uiBytesRead(0), m_uiPosition(0) {
    r1_call("FDataStream::FDataStream");
}
FDataStream::~FDataStream() { r1_call("FDataStream::~FDataStream"); }

static void streamWrite(FDataStream& stream, const void* data, unsigned bytes) {
    r1_call("FDataStream::Write");
    if (stream.GetDesiredEndianNess() != FEndian::ENDIAN_LITTLE)
        r1_unsupported("FDataStream::Write.endianness");
    if (stream.WriteIt(bytes, data) != bytes) r1_unsupported("FDataStream::Write.short_write");
}
#define R2_STREAM_SCALAR(T) void FDataStream::Write(const T& value) { streamWrite(*this, &value, sizeof value); }
R2_STREAM_SCALAR(char)
R2_STREAM_SCALAR(unsigned char)
R2_STREAM_SCALAR(short)
R2_STREAM_SCALAR(unsigned short)
R2_STREAM_SCALAR(int)
R2_STREAM_SCALAR(unsigned int)
R2_STREAM_SCALAR(unsigned long)
R2_STREAM_SCALAR(__int64)
R2_STREAM_SCALAR(unsigned __int64)
R2_STREAM_SCALAR(float)
R2_STREAM_SCALAR(GUID)
#undef R2_STREAM_SCALAR
void FDataStream::Write(const bool& value) { unsigned char byte = value ? 1 : 0; Write(byte); }
void FDataStream::Write(const std::string& value) {
    if (value.size() > UINT_MAX) r1_unsupported("FDataStream::Write.string_length");
    unsigned length = (unsigned)value.size();
    Write(length);
    streamWrite(*this, value.data(), length);
}
FDataStream& operator<<(FDataStream& stream, const std::string& value) {
    return stream.operator<<<std::string>(value);
}

// These closed CvEnumSerialization overloads are reached by VP's public Serialize visitors.
#define R2_STREAM_ENUM(T) FDataStream& operator<<(FDataStream& stream, const T& value) { return WriteBasicEnum<int>(stream, value); }
R2_STREAM_ENUM(ActivityTypes)
R2_STREAM_ENUM(ArtStyleTypes)
R2_STREAM_ENUM(AutomateTypes)
R2_STREAM_ENUM(BandwidthType)
R2_STREAM_ENUM(BuildTypes)
R2_STREAM_ENUM(BuildingClassTypes)
R2_STREAM_ENUM(BuildingTypes)
R2_STREAM_ENUM(ButtonPopupTypes)
R2_STREAM_ENUM(CalendarTypes)
R2_STREAM_ENUM(CityAIFocusTypes)
R2_STREAM_ENUM(CitySpecializationTypes)
R2_STREAM_ENUM(CivilizationTypes)
R2_STREAM_ENUM(ClimateTypes)
R2_STREAM_ENUM(DiploUIStateTypes)
R2_STREAM_ENUM(DirectionTypes)
R2_STREAM_ENUM(EndTurnBlockingTypes)
R2_STREAM_ENUM(EraTypes)
R2_STREAM_ENUM(GameMapTypes)
R2_STREAM_ENUM(GameMode)
R2_STREAM_ENUM(GameOptionTypes)
R2_STREAM_ENUM(GameSpeedTypes)
R2_STREAM_ENUM(GameStateTypes)
R2_STREAM_ENUM(GameTypes)
R2_STREAM_ENUM(GreatPeopleDirectiveTypes)
R2_STREAM_ENUM(HandicapTypes)
R2_STREAM_ENUM(ImprovementTypes)
R2_STREAM_ENUM(InvisibleTypes)
R2_STREAM_ENUM(LeaderHeadTypes)
R2_STREAM_ENUM(LeaderheadAnimationTypes)
R2_STREAM_ENUM(LeagueNameTypes)
R2_STREAM_ENUM(LeagueProjectTypes)
R2_STREAM_ENUM(LeagueSpecialSessionTypes)
R2_STREAM_ENUM(LeagueTypes)
R2_STREAM_ENUM(MissionAITypes)
R2_STREAM_ENUM(MissionTypes)
R2_STREAM_ENUM(NotificationTypes)
R2_STREAM_ENUM(OrderTypes)
R2_STREAM_ENUM(PlayerColorTypes)
R2_STREAM_ENUM(PlayerTypes)
R2_STREAM_ENUM(PolicyBranchTypes)
R2_STREAM_ENUM(ReligionTypes)
R2_STREAM_ENUM(ReplayMessageTypes)
R2_STREAM_ENUM(ResolutionDecisionTypes)
R2_STREAM_ENUM(ResolutionTypes)
R2_STREAM_ENUM(ResourceTypes)
R2_STREAM_ENUM(RouteTypes)
R2_STREAM_ENUM(SeaLevelTypes)
R2_STREAM_ENUM(SlotClaim)
R2_STREAM_ENUM(SlotStatus)
R2_STREAM_ENUM(StorageLocation)
R2_STREAM_ENUM(TeamTypes)
R2_STREAM_ENUM(TechTypes)
R2_STREAM_ENUM(TurnTimerTypes)
R2_STREAM_ENUM(UnitAITypes)
R2_STREAM_ENUM(UnitClassTypes)
R2_STREAM_ENUM(UnitTypes)
R2_STREAM_ENUM(VictoryTypes)
R2_STREAM_ENUM(VoteSourceTypes)
R2_STREAM_ENUM(VoteTypes)
R2_STREAM_ENUM(WorldSizeTypes)
#undef R2_STREAM_ENUM

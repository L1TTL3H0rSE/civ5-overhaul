// Real typed globals invoke the same declared constructors; unimplemented constructors abort.
// No fabricated sentinel values or zero-filled successful library objects.
#include "CvGameCoreDLLPCH.h"
#define CV_WORLD_BUILDER_MAP_IN_GAME
#include "CvWorldBuilderMap.h"

Localization::String Localization::String::Empty;
CvWorldBuilderMap::PlotMapData CvWorldBuilderMap::sm_kErrorPlotMapData;
CvWorldBuilderMap::PlotScenarioData CvWorldBuilderMap::sm_kErrorPlotScenarioData;
CvWorldBuilderMap::Player CvWorldBuilderMap::sm_kErrorPlayer;
CvWorldBuilderMap::Team CvWorldBuilderMap::sm_kErrorTeam;

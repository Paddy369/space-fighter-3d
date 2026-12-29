#include "MissionOneGameMode.h"

#include "EngineUtils.h"
#include "FighterPawn.h"
#include "MissionOneDirector.h"
#include "SpaceFighterHUD.h"

AMissionOneGameMode::AMissionOneGameMode()
{
	DefaultPawnClass = AFighterPawn::StaticClass();
	HUDClass = ASpaceFighterHUD::StaticClass();
}

void AMissionOneGameMode::ResetArena()
{
	UWorld* World = GetWorld();
	if (World)
	{
		if (TActorIterator<AMissionOneDirector> It(World); It)
		{
			It->RestartMission();
			return;
		}
	}
	Super::ResetArena();
}

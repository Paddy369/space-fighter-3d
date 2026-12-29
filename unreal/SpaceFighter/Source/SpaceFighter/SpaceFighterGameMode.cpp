#include "SpaceFighterGameMode.h"

#include "EngineUtils.h"
#include "FighterPawn.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerStart.h"
#include "SpaceFighterHUD.h"
#include "TargetShip.h"

ASpaceFighterGameMode::ASpaceFighterGameMode()
{
	DefaultPawnClass = AFighterPawn::StaticClass();
	HUDClass = ASpaceFighterHUD::StaticClass();
}

void ASpaceFighterGameMode::ResetArena()
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	FTransform SpawnXform = FTransform::Identity;
	if (TActorIterator<APlayerStart> It(World); It)
	{
		SpawnXform = It->GetActorTransform();
	}

	if (APlayerController* PC = World->GetFirstPlayerController())
	{
		if (AFighterPawn* Pawn = Cast<AFighterPawn>(PC->GetPawn()))
		{
			Pawn->ResetFlightState(SpawnXform);
		}
	}

	for (TActorIterator<ATargetShip> It(World); It; ++It)
	{
		It->ResetTarget();
	}
}

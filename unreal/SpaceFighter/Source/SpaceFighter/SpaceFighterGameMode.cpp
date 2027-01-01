#include "SpaceFighterGameMode.h"

#include "EngineUtils.h"
#include "FighterPawn.h"
#include "GameConfig.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerStart.h"
#include "MissionOneDirector.h"
#include "SpaceFighterHUD.h"
#include "TargetShip.h"

ASpaceFighterGameMode::ASpaceFighterGameMode()
{
	DefaultPawnClass = AFighterPawn::StaticClass();
	HUDClass = ASpaceFighterHUD::StaticClass();
}

void ASpaceFighterGameMode::BeginPlay()
{
	Super::BeginPlay();
}

void ASpaceFighterGameMode::RestartPlayer(AController* NewPlayer)
{
	Super::RestartPlayer(NewPlayer);

	// Keep FlightRange launching as the Terran Kestrel while MissionOne launches as KFS Vengeance (Vesper).
	UWorld* World = GetWorld();
	if (!World || !NewPlayer)
	{
		return;
	}
	const bool bHasDirector = TActorIterator<AMissionOneDirector>(World).operator bool();
	if (!bHasDirector)
	{
		if (AFighterPawn* Pawn = Cast<AFighterPawn>(NewPlayer->GetPawn()))
		{
			Pawn->DefaultShipKey = FName(TEXT("kestrel"));
			Pawn->Callsign = TEXT("Terran Kestrel");
			Pawn->ApplyShipByKey(Pawn->DefaultShipKey);
		}
	}
}

void ASpaceFighterGameMode::ResetArena()
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	if (TActorIterator<AMissionOneDirector> DirIt(World); DirIt)
	{
		DirIt->RestartMission();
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
			FSpaceGameConfig::Reload();
			Pawn->ResetFlightState(SpawnXform);
		}
	}

	for (TActorIterator<ATargetShip> It(World); It; ++It)
	{
		It->ResetTarget();
	}
}

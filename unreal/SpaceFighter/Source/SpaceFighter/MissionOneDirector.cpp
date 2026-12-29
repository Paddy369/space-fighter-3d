#include "MissionOneDirector.h"

#include "AIShip.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "FighterPawn.h"
#include "FleetCheckpoint.h"
#include "FighterProjectile.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformMisc.h"
#include "InputCoreTypes.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInterface.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Sound/SoundBase.h"
#include "SpaceEffectActor.h"
#include "SpaceEnvironment.h"
#include "UnrealClient.h"

AMissionOneDirector::AMissionOneDirector()
{
	PrimaryActorTick.bCanEverTick = true;
}

void AMissionOneDirector::BeginPlay()
{
	Super::BeginPlay();
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	CutsceneCamera = GetWorld()->SpawnActor<ACameraActor>(ACameraActor::StaticClass(), FVector(0, 0, 26000), FRotator(-80.f, 0.f, 0.f), Params);
	if (CutsceneCamera && CutsceneCamera->GetCameraComponent())
	{
		CutsceneCamera->GetCameraComponent()->FieldOfView = 62.f;
	}

	bSelfReviewMode = FParse::Param(FCommandLine::Get(), TEXT("SelfReview"));
	if (bSelfReviewMode)
	{
		GAreScreenMessagesEnabled = false;
		if (!FParse::Value(FCommandLine::Get(), TEXT("SelfReviewOut="), ReviewOutDir))
		{
			ReviewOutDir = FPaths::ConvertRelativePathToFull(FPaths::ProjectDir() / TEXT("../../build/review/latest"));
		}
		if (!FParse::Value(FCommandLine::Get(), TEXT("SelfReviewSuite="), ReviewSuite))
		{
			ReviewSuite = TEXT("core");
		}
		ReviewSuite = ReviewSuite.ToLower();
		// Isolate the automated campaign from every player save.
		FleetSlotPrefix = TEXT("FlightCheck_") + FGuid::NewGuid().ToString() + TEXT("_");
		IFileManager::Get().MakeDirectory(*ReviewOutDir, true);
		ReviewStep = 0;
		ReviewStage = 0;
		ReviewFramesLeft = 0;
		ReviewTimeSum = 0.f;
		ReviewFrameCount = 0;
		ReviewMaxZDriftCm = 0.f;
		ReviewShotJsonEntries.Empty();
	}
	StartMission(1);
}

void AMissionOneDirector::SaveFleet()
{
	TArray<FName>& Roster = Checkpoints.FindOrAdd(CurrentMission + 1);
	Roster = JumpedHulls;
	for (const auto& Ptr : AlliedShips)
	{
		const AAIShip* Ship = Ptr.Get();
		if (Ship && !Ship->bDestroyed && !Ship->bEscaped && !Ship->IsStationary())
		{
			Roster.Add(Ship->ShipKey);
		}
	}
	if (bSelfReviewMode && ReviewSuite != TEXT("flight")) return;
	UFleetCheckpoint* Save = CastChecked<UFleetCheckpoint>(UGameplayStatics::CreateSaveGameObject(UFleetCheckpoint::StaticClass()));
	Save->Hulls = Roster;
	const FString Slot = FleetSlotPrefix + FString::FromInt(CurrentMission + 1);
	if (!UGameplayStatics::SaveGameToSlot(Save, Slot, 0))
	{
		UE_LOG(LogTemp, Warning, TEXT("Could not write %s. Fleet retained for this session."), *Slot);
	}
}

void AMissionOneDirector::RestoreFleet()
{
	JumpedHulls.Reset();
	ReturningHulls.Reset();
	if (CurrentMission < 2 || CurrentMission > 4) return;
	if ((!bSelfReviewMode || ReviewSuite == TEXT("flight")) && !Checkpoints.Contains(CurrentMission))
	{
		const FString Slot = FleetSlotPrefix + FString::FromInt(CurrentMission);
		if (UGameplayStatics::DoesSaveGameExist(Slot, 0))
		{
			if (UFleetCheckpoint* Save = Cast<UFleetCheckpoint>(UGameplayStatics::LoadGameFromSlot(Slot, 0)))
			{
				Checkpoints.Add(CurrentMission, Save->Hulls);
			}
		}
	}
	for (FName Key : Checkpoints.FindRef(CurrentMission))
	{
		const FShipSpec* Spec = FShipCatalog::Find(Key);
		if (Spec && Spec->Faction == EShipFaction::Katuri && Spec->MaxSpeed > 0.f)
		{
			ReturningHulls.Add(Key);
		}
	}
}

void AMissionOneDirector::DeployVeterans()
{
	for (int32 I = 0; I < ReturningHulls.Num(); ++I)
	{
		// Five slots per rank, with room for a cruiser in any slot.
		const int32 Rank = I / 5;
		const int32 Count = FMath::Min(5, ReturningHulls.Num() - Rank * 5);
		const float Side = (I % 5 - (Count - 1) * 0.5f) * 7300.f;
		const float Rear = CurrentMission == 3 ? 2300.f : -7200.f;
		const FVector Position = BaseLocation + FVector(Rear - Rank * 7600.f, Side, 0.f);
		AAIShip* Ship = SpawnFleetShip(ReturningHulls[I], EShipFaction::Katuri, Position,
			FRotator(0, CurrentMission == 2 ? 26 : 18, 0), false, true);
		if (!Ship) continue;
		Ship->HomeLocation = Position;
		Ship->Behavior = CurrentMission == 2 ? EAIBehavior::HoldBase : EAIBehavior::Combat;
	}
	InitialAllies = AlliedShips.Num();
}

void AMissionOneDirector::ClearAllShips()
{
	for (TActorIterator<AAIShip> It(GetWorld()); It; ++It)
	{
		It->Destroy();
	}
	for (TActorIterator<AFighterProjectile> It(GetWorld()); It; ++It)
	{
		It->Destroy();
	}
	for (TActorIterator<ASpaceEffectActor> It(GetWorld()); It; ++It)
	{
		It->Destroy();
	}
	InvasionLine.Reset();
	DefenseLine.Reset();
	RamWing.Reset();
	CutsceneShips.Empty();
	AlliedShips.Empty();
	HostileShips.Empty();
	ObjectiveStations.Empty();
	BossOutpost.Reset();
}

AAIShip* AMissionOneDirector::SpawnFleetShip(FName Key, EShipFaction Faction, const FVector& Location,
                                             const FRotator& Rotation, bool bCutscene,
                                             bool bAlliedObjective, const FString& Callsign)
{
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AAIShip* Ship = GetWorld()->SpawnActor<AAIShip>(
		AAIShip::StaticClass(), FVector(Location.X, Location.Y, 0.f), FRotator(0.f, Rotation.Yaw, 0.f), Params);
	if (!Ship) return nullptr;

	Ship->bCutsceneShip = bCutscene;
	Ship->bIsAlliedObjective = bAlliedObjective;
	Ship->HomeLocation = BaseLocation;
	Ship->JumpPointLocation = JumpPointLocation;
	Ship->ConfigureShip(Key, Faction, Callsign);
	const bool bStoryboard = bSelfReviewMode && ReviewSuite != TEXT("flight");
	if (CurrentMission <= 3 && !Ship->IsStationary() && !bStoryboard && Phase != EMissionPhase::Defeat)
	{
		const bool bFriendly = Faction == EShipFaction::Katuri;
		const int32 Index = bCutscene ? CutsceneShips.Num() : (bFriendly ? AlliedShips.Num() : HostileShips.Num());
		float Delay = (Index % 6) * 0.095f;
		if (Phase == EMissionPhase::IntroCutscene && !bCutscene)
		{
			if (CurrentMission == 2 && bFriendly && Index < 5) Delay += 3.1f;
			if (CurrentMission == 3)
			{
				if (bFriendly) Delay += 10.4f + 0.32f * (Index / 5);
				else if (Index >= 5) Delay += 5.4f;
			}
		}
		ASpaceEffectActor::WarpIn(Ship, Delay);
	}
	else if (CurrentMission > 3 && !Ship->IsStationary())
	{
		ASpaceEffectActor::SpawnWarpFlash(GetWorld(), Location, FShipCatalog::FactionAccent(Faction));
	}
	if (!bCutscene && Phase == EMissionPhase::IntroCutscene && CurrentMission <= 3)
	{
		Ship->SetActorTickEnabled(false);
	}

	if (bCutscene) CutsceneShips.Add(Ship);
	else if (bAlliedObjective || Faction == EShipFaction::Katuri) AlliedShips.Add(Ship);
	else HostileShips.Add(Ship);
	return Ship;
}

AAIShip* AMissionOneDirector::SpawnCarrierCraft(AAIShip* Carrier, FName CraftKey, const FVector& Location, const FRotator& Rotation)
{
	if (!Carrier || Carrier->bDestroyed || Carrier->bCutsceneShip) return nullptr;
	AAIShip* Craft = SpawnFleetShip(CraftKey, Carrier->Faction, Location, Rotation, false,
	                                Carrier->Faction == EShipFaction::Katuri);
	if (Craft)
	{
		Craft->Behavior = EAIBehavior::Combat;
	}
	return Craft;
}

void AMissionOneDirector::SetOverheadCamera(const FVector& Focus, float Height)
{
	if (!CutsceneCamera) return;
	// Classic 2D-style overhead tactical camera tilted slightly for crisp 3D depth.
	const FVector Loc(Focus.X - Height * 0.22f, Focus.Y, Height);
	CutsceneCamera->SetActorLocation(Loc);
	CutsceneCamera->SetActorRotation((FVector(Focus.X, Focus.Y, 0.f) - Loc).Rotation());
}

void AMissionOneDirector::StartMission(int32 MissionNumber)
{
	ClearAllShips();
	CurrentMission = FMath::Clamp(MissionNumber, 1, 10);
	RestoreFleet();
	Phase = EMissionPhase::IntroCutscene;
	PhaseTime = 0.f;
	WaveTime = 0.f;
	DispatchTimer = 0.f;
	FinaleExplosionTimer = 0.f;
	DispatchedCount = 0;
	EscapedAllies = 0;
	TransportsTotal = 0;
	TransportsDestroyed = 0;
	TransportsEscaped = 0;
	SuppliesTotal = 12;
	SuppliesDelivered = 0;
	SuppliesLost = 0;
	MaxSuppliesLost = 6;
	StationGroupLabel.Empty();
	bFinaleActive = false;
	bFlagA = bFlagB = bFlagC = bFlagD = bReinforcementsReady = false;
	bAllEscapedNotice = bAlmostClearShown = false;

	switch (CurrentMission)
	{
	case 1:
		MissionTitle = TEXT("MISSION ONE  —  DEFILERS");
		BaseLocation = FVector(-18000.f, -10000.f, 0.f);
		CaptionBody = TEXT("Sirius Prime  ·  The Katuri Homeworld");
		break;
	case 2:
		MissionTitle = TEXT("MISSION TWO  —  THE GATHERING");
		BaseLocation = FVector(-18000.f, -10000.f, 0.f);
		JumpPointLocation = FVector(38000.f, 18000.f, 0.f);
		CaptionBody = TEXT("Additional reinforcements arriving at Sirius Prime");
		break;
	case 3:
		MissionTitle = TEXT("MISSION THREE  —  SYSTEM'S EDGE");
		BaseLocation = FVector(-24000.f, -10000.f, 0.f);
		CaptionBody = TEXT("United Fleet border outpost detected");
		break;
	case 4:
		MissionTitle = TEXT("MISSION FOUR  —  TRANSPORT ALLEY");
		BaseLocation = FVector(-10000.f, -4000.f, 0.f);
		JumpPointLocation = FVector(44000.f, 18000.f, 0.f);
		CaptionBody = TEXT("Entering the Wolf 359 System");
		break;
	case 5:
		MissionTitle = TEXT("MISSION FIVE  —  SIEGE LINES");
		BaseLocation = FVector(-12000.f, 0.f, 0.f);
		CaptionBody = TEXT("Wolf 359 Outer Lines  ·  Terran patrol closing");
		break;
	case 6:
		MissionTitle = TEXT("MISSION SIX  —  DESPERATE TIMES");
		BaseLocation = FVector(18000.f, -8000.f, 0.f);
		CaptionBody = TEXT("Tarymar  ·  Wolf 359 System Main World");
		break;
	case 7:
		MissionTitle = TEXT("MISSION SEVEN  —  STARBASE 69");
		BaseLocation = FVector(-24000.f, 0.f, 0.f);
		JumpPointLocation = FVector(28000.f, 0.f, 0.f);
		CaptionBody = TEXT("Centauri System  ·  Starbase 69 resupply");
		break;
	case 8:
		MissionTitle = TEXT("MISSION EIGHT  —  CARRIER BATTLE");
		BaseLocation = FVector(-22000.f, 0.f, 0.f);
		CaptionBody = TEXT("Saturn Orbit  ·  Assault on the Terran Home System");
		break;
	case 9:
		MissionTitle = TEXT("MISSION NINE  —  GOD OF WAR");
		BaseLocation = FVector(-26000.f, -14000.f, 0.f);
		CaptionBody = TEXT("Mars Orbit  ·  United Fleet orbital fortress ring");
		break;
	case 10:
	default:
		MissionTitle = TEXT("FINAL MISSION  —  APOCALYPSE NOW");
		BaseLocation = FVector(-28000.f, 14000.f, 0.f);
		CaptionBody = TEXT("Earth Orbit  ·  The day of Katuri revenge");
		break;
	}
	CaptionTitle = MissionTitle;
	ObjectiveText = TEXT("Opening Cutscene");

	if (TActorIterator<ASpaceEnvironment> EnvIt(GetWorld()); EnvIt)
	{
		EnvIt->SetSectorVisuals(CurrentMission);
		if (CurrentMission == 2)
		{
			EnvIt->SetJumpPoint(true, JumpPointLocation, FLinearColor(1.0f, 0.82f, 0.28f));
		}
		else if (CurrentMission == 4)
		{
			EnvIt->SetJumpPoint(true, JumpPointLocation, FLinearColor(1.0f, 0.34f, 0.16f));
		}
		else if (CurrentMission == 7)
		{
			EnvIt->SetJumpPoint(true, JumpPointLocation, FLinearColor(0.30f, 0.94f, 0.88f));
		}
		else
		{
			EnvIt->SetJumpPoint(false, JumpPointLocation);
		}
	}

	if (AFighterPawn* Player = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0)))
	{
		Player->ApplyShipByKey(FName(TEXT("vesper")));
		Player->Callsign = TEXT("KFS Vengeance");
		Player->ResetFlightState(FTransform(FRotator::ZeroRotator, BaseLocation + FVector(7500.f, 0.f, 0.f)));
		Player->SetCutsceneControl(true);
		Player->HullMesh->SetVisibility(false, true);
	}

	if (APlayerController* PC = GetWorld()->GetFirstPlayerController())
	{
		SetOverheadCamera(BaseLocation, 65000.f);
		if (CutsceneCamera) PC->SetViewTargetWithBlend(CutsceneCamera, 0.f);
	}
}

void AMissionOneDirector::RestartMission()
{
	Score = 0;
	Kills = 0;
	StartMission(CurrentMission);
}

void AMissionOneDirector::SkipIntro()
{
	if (Phase != EMissionPhase::IntroCutscene) return;
	ClearAllShips();
	Phase = EMissionPhase::CombatWave1;
	SetupMissionCombat(CurrentMission, true);
	FinishIntroIntoCombat();
}

void AMissionOneDirector::FinishIntroIntoCombat()
{
	Phase = EMissionPhase::CombatWave1;
	PhaseTime = 0.f;
	if (CurrentMission <= 3)
	{
		for (TActorIterator<AAIShip> It(GetWorld()); It; ++It)
		{
			if (!It->bCutsceneShip) It->SetActorTickEnabled(true);
		}
		CaptionTitle = CombatTitle;
		CaptionBody = CombatBody;
	}
	if (AFighterPawn* Player = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0)))
	{
		Player->SetCutsceneControl(false);
		Player->HullMesh->SetVisibility(true, true);
		if (APlayerController* PC = GetWorld()->GetFirstPlayerController())
		{
			PC->SetViewTargetWithBlend(Player, CurrentMission <= 3 ? 0.f : 0.85f);
		}
	}
}

void AMissionOneDirector::SpawnSupplyPair()
{
	if (DispatchedCount >= SuppliesTotal) return;
	for (int32 i = 0; i < 2 && DispatchedCount < SuppliesTotal; ++i)
	{
		const float OffsetY = (i == 0 ? -3600.f : 3600.f) + FMath::FRandRange(-800.f, 800.f);
		const FVector SpawnLoc = BaseLocation + FVector(-4500.f + i * 1600.f, OffsetY, 0.f);
		const FRotator Facing(0.f, (JumpPointLocation - SpawnLoc).Rotation().Yaw, 0.f);
		if (AAIShip* Transport = SpawnFleetShip(FName(TEXT("nymph")), EShipFaction::Katuri, SpawnLoc, Facing,
		                                        false, true, TEXT("Supply Transport")))
		{
			Transport->Behavior = EAIBehavior::TransportRun;
			Transport->JumpPointLocation = JumpPointLocation;
		}
		DispatchedCount++;
	}
}

void AMissionOneDirector::SetupMissionCombat(int32 MissionNumber, bool bStartCombatPhase)
{
	if (MissionNumber == 1)
	{
		const TArray<TPair<FName, FVector>> Allies = {
			{ FName(TEXT("scarab")),   BaseLocation + FVector(0.f,    -8400.f, 0.f) },
			{ FName(TEXT("sickle")),   BaseLocation + FVector(4200.f, -5600.f, 0.f) },
			{ FName(TEXT("nautilus")), BaseLocation + FVector(2800.f,     0.f, 0.f) },
			{ FName(TEXT("sickle")),   BaseLocation + FVector(4200.f,  5600.f, 0.f) },
			{ FName(TEXT("scarab")),   BaseLocation + FVector(0.f,     8400.f, 0.f) },
		};
		InitialAllies = Allies.Num();
		for (const auto& Entry : Allies)
		{
			if (AAIShip* Ally = SpawnFleetShip(Entry.Key, EShipFaction::Katuri, Entry.Value, FRotator::ZeroRotator, false, true))
			{
				Ally->Behavior = EAIBehavior::HoldBase;
				Ally->HomeLocation = Entry.Value;
				Ally->PatrolRadius = 4200.f;
				Ally->DefenseRadius = 21000.f;
			}
		}
		if (AFighterPawn* Player = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0)))
		{
			const FVector Loc = BaseLocation + FVector(16500.f, 0.f, 0.f);
			Player->ResetFlightState(FTransform(FRotator::ZeroRotator, Loc));
			Player->HullMesh->SetVisibility(true, true);
			ASpaceEffectActor::SpawnWarpFlash(GetWorld(), Loc, FShipCatalog::FactionAccent(EShipFaction::Katuri), 2.4f);
		}
		StartM1Wave(1, bStartCombatPhase);
	}
	else if (MissionNumber == 2)
	{
		const TArray<TPair<FName, FVector>> Allies = {
			{ FName(TEXT("mite")),     BaseLocation + FVector(0.f,    -8400.f, 0.f) },
			{ FName(TEXT("scarab")),   BaseLocation + FVector(4800.f, -5700.f, 0.f) },
			{ FName(TEXT("nautilus")), BaseLocation + FVector(4500.f,     0.f, 0.f) },
			{ FName(TEXT("mite")),     BaseLocation + FVector(4800.f,  5700.f, 0.f) },
			{ FName(TEXT("sickle")),   BaseLocation + FVector(0.f,     8400.f, 0.f) },
		};
		InitialAllies = Allies.Num();
		EscapedAllies = 0;
		DispatchedCount = 0;
		DispatchTimer = 2.0f;
		for (const auto& Entry : Allies)
		{
			if (AAIShip* Ally = SpawnFleetShip(Entry.Key, EShipFaction::Katuri, Entry.Value, FRotator::ZeroRotator, false, true))
			{
				Ally->Behavior = EAIBehavior::HoldBase;
				Ally->HomeLocation = Entry.Value;
				Ally->DefenseRadius = 19000.f;
			}
		}
		DeployVeterans();
		if (AFighterPawn* Player = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0)))
		{
			const FVector Loc = BaseLocation + FVector(11500.f, 1200.f, 0.f);
			Player->ResetFlightState(FTransform(FRotator(0.f, 24.f, 0.f), Loc));
			Player->HullMesh->SetVisibility(true, true);
		}
		if (TActorIterator<ASpaceEnvironment> EnvIt(GetWorld()); EnvIt)
		{
			EnvIt->SetJumpPoint(true, JumpPointLocation, FLinearColor(1.0f, 0.82f, 0.28f));
		}
		StartM2Wave(1, bStartCombatPhase);
	}
	else if (MissionNumber == 3)
	{
		const FVector OutpostPos(26000.f, 12000.f, 0.f);
		StationGroupLabel = TEXT("TERRAN OUTPOST");
		AAIShip* Outpost = SpawnFleetShip(FName(TEXT("outpost")), EShipFaction::Terran, OutpostPos,
		                                  FRotator(0.f, 210.f, 0.f), false, false, TEXT("Terran Outpost"));
		if (Outpost)
		{
			Outpost->bIsBossOutpost = true;
			Outpost->Behavior = EAIBehavior::StationaryOutpost;
			BossOutpost = Outpost;
			ObjectiveStations.Add(Outpost);
		}
		SpawnFleetShip(FName(TEXT("lancer")),  EShipFaction::Terran, OutpostPos + FVector(-9000.f, -6000.f, 0.f), FRotator(0.f, 200.f, 0.f), false);
		SpawnFleetShip(FName(TEXT("anvil")),   EShipFaction::Terran, OutpostPos + FVector(-11000.f, 3500.f, 0.f), FRotator(0.f, 200.f, 0.f), false);
		SpawnFleetShip(FName(TEXT("corsair")), EShipFaction::Terran, OutpostPos + FVector(-6000.f, -10500.f, 0.f), FRotator(0.f, 195.f, 0.f), false);
		SpawnFleetShip(FName(TEXT("corsair")), EShipFaction::Terran, OutpostPos + FVector(-4000.f,  10000.f, 0.f), FRotator(0.f, 210.f, 0.f), false);

		SpawnFleetShip(FName(TEXT("bulwark")), EShipFaction::Terran, FVector(48000.f, -20000.f, 0.f), FRotator(0.f, 155.f, 0.f), false);
		SpawnFleetShip(FName(TEXT("kestrel")), EShipFaction::Terran, FVector(46000.f, -15000.f, 0.f), FRotator(0.f, 155.f, 0.f), false);
		SpawnFleetShip(FName(TEXT("hornet")),  EShipFaction::Terran, FVector(44000.f, -24000.f, 0.f), FRotator(0.f, 155.f, 0.f), false);
		SpawnFleetShip(FName(TEXT("lancer")),  EShipFaction::Terran, FVector(12000.f,  46000.f, 0.f), FRotator(0.f, -110.f, 0.f), false);
		SpawnFleetShip(FName(TEXT("kestrel")), EShipFaction::Terran, FVector(8000.f,   44000.f, 0.f), FRotator(0.f, -110.f, 0.f), false);

		// The escort screen enters weapons range first, giving the pilot cover.
		const FVector Vanguard = BaseLocation + FVector(10000.f, 4100.f, 0.f);
		const TArray<TPair<FName, FVector>> Assault = {
			{ FName(TEXT("manta")),    Vanguard + FVector(0.f,    -4500.f, 0.f) },
			{ FName(TEXT("nautilus")), Vanguard + FVector(3000.f,  4500.f, 0.f) },
			{ FName(TEXT("sickle")),   Vanguard + FVector(7600.f, -3800.f, 0.f) },
			{ FName(TEXT("sickle")),   Vanguard + FVector(8400.f,  3500.f, 0.f) },
			{ FName(TEXT("scarab")),   Vanguard + FVector(8200.f,     0.f, 0.f) },
		};
		InitialAllies = Assault.Num();
		for (const auto& Entry : Assault)
		{
			if (AAIShip* Ally = SpawnFleetShip(Entry.Key, EShipFaction::Katuri, Entry.Value, FRotator(0.f, 18.f, 0.f), false, true))
			{
				Ally->Behavior = EAIBehavior::Combat;
			}
		}
		DeployVeterans();
		if (AFighterPawn* Player = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0)))
		{
			const FVector Loc = BaseLocation + FVector(7600.f, 2800.f, 0.f);
			Player->ResetFlightState(FTransform(FRotator(0.f, 18.f, 0.f), Loc));
			Player->HullMesh->SetVisibility(true, true);
		}
		if (bStartCombatPhase) Phase = EMissionPhase::CombatWave1;
		WaveTime = 0.f;
		CaptionTitle = TEXT("SYSTEM'S EDGE");
		CaptionBody = TEXT("Clear the escorts and outpost. Keep one ally alive.");
		ObjectiveText = TEXT("Clear the outpost and escorts · Keep one ally alive");
	}
	else if (MissionNumber == 4)
	{
		TransportsTotal = 10;
		TransportsDestroyed = 0;
		TransportsEscaped = 0;
		const TArray<TPair<FName, FVector>> Allies = {
			{ FName(TEXT("scarab")),   BaseLocation + FVector(-2000.f, -5500.f, 0.f) },
			{ FName(TEXT("talon")),    BaseLocation + FVector( 1500.f, -2800.f, 0.f) },
			{ FName(TEXT("nautilus")), BaseLocation + FVector( 1200.f,  2600.f, 0.f) },
			{ FName(TEXT("talon")),    BaseLocation + FVector(-1500.f,  5200.f, 0.f) },
		};
		InitialAllies = Allies.Num();
		for (const auto& Entry : Allies)
		{
			if (AAIShip* Ally = SpawnFleetShip(Entry.Key, EShipFaction::Katuri, Entry.Value, FRotator(0.f, 22.f, 0.f), false, true))
			{
				Ally->Behavior = EAIBehavior::Combat;
			}
		}
		DeployVeterans();
		if (AFighterPawn* Player = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0)))
		{
			Player->ResetFlightState(FTransform(FRotator(0.f, 22.f, 0.f), BaseLocation + FVector(8500.f, 0.f, 0.f)));
			Player->HullMesh->SetVisibility(true, true);
		}
		if (TActorIterator<ASpaceEnvironment> EnvIt(GetWorld()); EnvIt)
		{
			EnvIt->SetJumpPoint(true, JumpPointLocation, FLinearColor(1.0f, 0.34f, 0.16f));
		}
		StartM4Wave(1, bStartCombatPhase);
	}
	else if (MissionNumber == 5)
	{
		const TArray<TPair<FName, FVector>> Allies = {
			{ FName(TEXT("nautilus")), BaseLocation + FVector( 1500.f,     0.f, 0.f) },
			{ FName(TEXT("sickle")),   BaseLocation + FVector( 3800.f, -4200.f, 0.f) },
			{ FName(TEXT("talon")),    BaseLocation + FVector( 3800.f,  4200.f, 0.f) },
			{ FName(TEXT("scarab")),   BaseLocation + FVector(-2000.f, -6200.f, 0.f) },
			{ FName(TEXT("scarab")),   BaseLocation + FVector(-2000.f,  6200.f, 0.f) },
		};
		InitialAllies = Allies.Num();
		for (const auto& Entry : Allies)
		{
			if (AAIShip* Ally = SpawnFleetShip(Entry.Key, EShipFaction::Katuri, Entry.Value, FRotator::ZeroRotator, false, true))
			{
				Ally->Behavior = EAIBehavior::HoldBase;
				Ally->DefenseRadius = 26000.f;
			}
		}
		if (AFighterPawn* Player = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0)))
		{
			Player->ResetFlightState(FTransform(FRotator::ZeroRotator, BaseLocation + FVector(10000.f, 0.f, 0.f)));
			Player->HullMesh->SetVisibility(true, true);
		}
		StartM5Wave(1, bStartCombatPhase);
	}
	else if (MissionNumber == 6)
	{
		StationGroupLabel = TEXT("TARYMAR CITADELS");
		const TArray<FVector> CitadelOffsets = {
			FVector(-12000.f, -16500.f, 0.f),
			FVector( 12000.f,  16500.f, 0.f),
		};
		for (const FVector& Off : CitadelOffsets)
		{
			if (AAIShip* Cit = SpawnFleetShip(FName(TEXT("citadel")), EShipFaction::Katuri, BaseLocation + Off,
			                                  FRotator(0.f, 180.f, 0.f), false, true, TEXT("Tarymar Citadel")))
			{
				Cit->Behavior = EAIBehavior::StationaryOutpost;
				ObjectiveStations.Add(Cit);
				if (!BossOutpost.IsValid()) BossOutpost = Cit;
			}
		}
		const TArray<TPair<FName, FVector>> Allies = {
			{ FName(TEXT("manta")),    BaseLocation + FVector( -4500.f,  4500.f, 0.f) },
			{ FName(TEXT("nautilus")), BaseLocation + FVector( -5500.f, -4500.f, 0.f) },
			{ FName(TEXT("sickle")),   BaseLocation + FVector(-10500.f,  3000.f, 0.f) },
			{ FName(TEXT("talon")),    BaseLocation + FVector(-11000.f, -6000.f, 0.f) },
			{ FName(TEXT("talon")),    BaseLocation + FVector(  2000.f,  6500.f, 0.f) },
		};
		InitialAllies = CitadelOffsets.Num() + Allies.Num();
		for (const auto& Entry : Allies)
		{
			if (AAIShip* Ally = SpawnFleetShip(Entry.Key, EShipFaction::Katuri, Entry.Value, FRotator(0.f, 180.f, 0.f), false, true))
			{
				Ally->Behavior = EAIBehavior::HoldBase;
				Ally->DefenseRadius = 28000.f;
			}
		}
		if (AFighterPawn* Player = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0)))
		{
			Player->ResetFlightState(FTransform(FRotator(0.f, 180.f, 0.f), BaseLocation + FVector(-12000.f, 0.f, 0.f)));
			Player->HullMesh->SetVisibility(true, true);
		}
		StartM6Wave(1, bStartCombatPhase);
	}
	else if (MissionNumber == 7)
	{
		StationGroupLabel = TEXT("STARBASE 69");
		SuppliesTotal = 12;
		SuppliesDelivered = 0;
		SuppliesLost = 0;
		MaxSuppliesLost = 6;
		DispatchedCount = 0;
		DispatchTimer = 12.5f;

		AAIShip* SB = SpawnFleetShip(FName(TEXT("starbase")), EShipFaction::Katuri, JumpPointLocation,
		                             FRotator(0.f, 180.f, 0.f), false, true, TEXT("Starbase 69"));
		if (SB)
		{
			SB->Behavior = EAIBehavior::StationaryOutpost;
			BossOutpost = SB;
			ObjectiveStations.Add(SB);
		}

		const TArray<TPair<FName, FVector>> GuardAtBase = {
			{ FName(TEXT("manta")),    JumpPointLocation + FVector(-16500.f, -11500.f, 0.f) },
			{ FName(TEXT("nautilus")), JumpPointLocation + FVector(-16500.f,  11500.f, 0.f) },
		};
		for (const auto& Entry : GuardAtBase)
		{
			if (AAIShip* Ally = SpawnFleetShip(Entry.Key, EShipFaction::Katuri, Entry.Value, FRotator(0.f, 180.f, 0.f), false, true))
			{
				Ally->Behavior = EAIBehavior::HoldBase;
				Ally->HomeLocation = JumpPointLocation;
				Ally->DefenseRadius = 28000.f;
			}
		}
		const TArray<TPair<FName, FVector>> Escorts = {
			{ FName(TEXT("sickle")), BaseLocation + FVector(3500.f, -4500.f, 0.f) },
			{ FName(TEXT("talon")),  BaseLocation + FVector(3500.f,  4500.f, 0.f) },
		};
		for (const auto& Entry : Escorts)
		{
			if (AAIShip* Ally = SpawnFleetShip(Entry.Key, EShipFaction::Katuri, Entry.Value, FRotator::ZeroRotator, false, true))
			{
				Ally->Behavior = EAIBehavior::Combat;
			}
		}
		InitialAllies = 1 + GuardAtBase.Num() + Escorts.Num();

		if (AFighterPawn* Player = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0)))
		{
			Player->ResetFlightState(FTransform(FRotator::ZeroRotator, BaseLocation + FVector(8000.f, 0.f, 0.f)));
			Player->HullMesh->SetVisibility(true, true);
		}
		if (TActorIterator<ASpaceEnvironment> EnvIt(GetWorld()); EnvIt)
		{
			EnvIt->SetJumpPoint(true, JumpPointLocation, FLinearColor(0.30f, 0.94f, 0.88f));
		}
		SpawnSupplyPair();
		StartM7Wave(1, bStartCombatPhase);
	}
	else if (MissionNumber == 8)
	{
		const TArray<TPair<FName, FVector>> Fleet = {
			{ FName(TEXT("chrysalis")), BaseLocation + FVector(-5500.f, -11500.f, 0.f) },
			{ FName(TEXT("calyx")),     BaseLocation + FVector(-4500.f,  11500.f, 0.f) },
			{ FName(TEXT("manta")),     BaseLocation + FVector( 3500.f,  -7500.f, 0.f) },
			{ FName(TEXT("nautilus")),  BaseLocation + FVector( 3500.f,   7500.f, 0.f) },
			{ FName(TEXT("sickle")),    BaseLocation + FVector( 8000.f,  -3600.f, 0.f) },
			{ FName(TEXT("sickle")),    BaseLocation + FVector( 8000.f,   3600.f, 0.f) },
			{ FName(TEXT("talon")),     BaseLocation + FVector(10500.f,  -9500.f, 0.f) },
			{ FName(TEXT("talon")),     BaseLocation + FVector(10500.f,   9500.f, 0.f) },
		};
		InitialAllies = Fleet.Num();
		for (const auto& Entry : Fleet)
		{
			if (AAIShip* Ally = SpawnFleetShip(Entry.Key, EShipFaction::Katuri, Entry.Value, FRotator::ZeroRotator, false, true))
			{
				Ally->Behavior = EAIBehavior::Combat;
			}
		}
		if (AFighterPawn* Player = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0)))
		{
			Player->ResetFlightState(FTransform(FRotator::ZeroRotator, BaseLocation + FVector(12000.f, 0.f, 0.f)));
			Player->HullMesh->SetVisibility(true, true);
		}
		StartM8Wave(1, bStartCombatPhase);
	}
	else if (MissionNumber == 9)
	{
		StationGroupLabel = TEXT("MARS OUTPOSTS");
		const TArray<FVector> OutpostLocs = {
			FVector( -2000.f, 24000.f, 0.f),
			FVector( 24000.f,  2000.f, 0.f),
			FVector( 42000.f, 28000.f, 0.f),
		};
		for (int32 i = 0; i < OutpostLocs.Num(); ++i)
		{
			if (AAIShip* OP = SpawnFleetShip(FName(TEXT("outpost")), EShipFaction::Terran, OutpostLocs[i],
			                                 FRotator(0.f, 215.f + i * 25.f, 0.f), false, false,
			                                 FString::Printf(TEXT("Mars Outpost %d"), i + 1)))
			{
				OP->bIsBossOutpost = true;
				OP->Behavior = EAIBehavior::StationaryOutpost;
				ObjectiveStations.Add(OP);
				if (!BossOutpost.IsValid()) BossOutpost = OP;
			}
		}
		SpawnFleetShip(FName(TEXT("bastion")), EShipFaction::Terran, FVector(18000.f,  18000.f, 0.f), FRotator(0.f, 215.f, 0.f), false);
		SpawnFleetShip(FName(TEXT("halberd")), EShipFaction::Terran, FVector( 6000.f,   7000.f, 0.f), FRotator(0.f, 210.f, 0.f), false);
		SpawnFleetShip(FName(TEXT("lancer")),  EShipFaction::Terran, FVector(18000.f,  -8000.f, 0.f), FRotator(0.f, 210.f, 0.f), false);
		SpawnFleetShip(FName(TEXT("lancer")),  EShipFaction::Terran, FVector(32000.f,  16000.f, 0.f), FRotator(0.f, 220.f, 0.f), false);
		SpawnFleetShip(FName(TEXT("bulwark")), EShipFaction::Terran, FVector(10000.f,  28000.f, 0.f), FRotator(0.f, 200.f, 0.f), false);
		SpawnFleetShip(FName(TEXT("bulwark")), EShipFaction::Terran, FVector(28000.f,  28000.f, 0.f), FRotator(0.f, 225.f, 0.f), false);
		SpawnFleetShip(FName(TEXT("hornet")),  EShipFaction::Terran, FVector(-14000.f, 18000.f, 0.f), FRotator(0.f, 205.f, 0.f), false);
		SpawnFleetShip(FName(TEXT("hornet")),  EShipFaction::Terran, FVector( 12000.f, -2500.f, 0.f), FRotator(0.f, 195.f, 0.f), false);
		SpawnFleetShip(FName(TEXT("dart")),    EShipFaction::Terran, FVector(  2000.f,  -500.f, 0.f), FRotator(0.f, 215.f, 0.f), false);
		SpawnFleetShip(FName(TEXT("dart")),    EShipFaction::Terran, FVector( 16000.f, 36000.f, 0.f), FRotator(0.f, 225.f, 0.f), false);

		const TArray<TPair<FName, FVector>> Assault = {
			{ FName(TEXT("calyx")),    BaseLocation + FVector(-8000.f,  4500.f, 0.f) },
			{ FName(TEXT("manta")),    BaseLocation + FVector( 2000.f, -6500.f, 0.f) },
			{ FName(TEXT("nautilus")), BaseLocation + FVector( 2500.f,  8500.f, 0.f) },
			{ FName(TEXT("sickle")),   BaseLocation + FVector( 7500.f, -2500.f, 0.f) },
			{ FName(TEXT("sickle")),   BaseLocation + FVector( 7500.f,  5000.f, 0.f) },
			{ FName(TEXT("talon")),    BaseLocation + FVector(10500.f,  1500.f, 0.f) },
		};
		InitialAllies = Assault.Num();
		for (const auto& Entry : Assault)
		{
			if (AAIShip* Ally = SpawnFleetShip(Entry.Key, EShipFaction::Katuri, Entry.Value, FRotator(0.f, 32.f, 0.f), false, true))
			{
				Ally->Behavior = EAIBehavior::Combat;
			}
		}
		if (AFighterPawn* Player = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0)))
		{
			Player->ResetFlightState(FTransform(FRotator(0.f, 32.f, 0.f), BaseLocation + FVector(11500.f, 4000.f, 0.f)));
			Player->HullMesh->SetVisibility(true, true);
		}
		if (bStartCombatPhase) Phase = EMissionPhase::CombatWave1;
		WaveTime = 0.f;
		CaptionTitle = TEXT("GOD OF WAR");
		CaptionBody = TEXT("Destroy all 3 Terran Outposts and clear Mars orbit!");
		ObjectiveText = TEXT("Destroy Mars Outposts (3) & fleet");
	}
	else // Mission 10
	{
		StationGroupLabel = TEXT("EARTH DEFENSES");
		AAIShip* Fortress = SpawnFleetShip(FName(TEXT("fortress")), EShipFaction::Terran, FVector(26000.f, -8000.f, 0.f),
		                                   FRotator(0.f, 150.f, 0.f), false, false, TEXT("Terran Earth Fortress"));
		if (Fortress)
		{
			Fortress->bIsBossOutpost = true;
			Fortress->Behavior = EAIBehavior::StationaryOutpost;
			BossOutpost = Fortress;
			ObjectiveStations.Add(Fortress);
		}
		AAIShip* OP = SpawnFleetShip(FName(TEXT("outpost")), EShipFaction::Terran, FVector(48000.f, -28000.f, 0.f),
		                             FRotator(0.f, 165.f, 0.f), false, false, TEXT("Earth Defense Outpost"));
		if (OP)
		{
			OP->bIsBossOutpost = true;
			OP->Behavior = EAIBehavior::StationaryOutpost;
			ObjectiveStations.Add(OP);
		}

		// Earth Home Fleet (spaced cleanly in a crescent ahead/flanking the Fortress).
		SpawnFleetShip(FName(TEXT("haven")),   EShipFaction::Terran, FVector(22000.f,  12000.f, 0.f), FRotator(0.f, 155.f, 0.f), false);
		SpawnFleetShip(FName(TEXT("bastion")), EShipFaction::Terran, FVector( 8000.f,  -2000.f, 0.f), FRotator(0.f, 155.f, 0.f), false);
		SpawnFleetShip(FName(TEXT("bastion")), EShipFaction::Terran, FVector(26000.f, -25000.f, 0.f), FRotator(0.f, 145.f, 0.f), false);
		SpawnFleetShip(FName(TEXT("halberd")), EShipFaction::Terran, FVector( 4000.f, -13500.f, 0.f), FRotator(0.f, 150.f, 0.f), false);
		SpawnFleetShip(FName(TEXT("halberd")), EShipFaction::Terran, FVector(12000.f,   9000.f, 0.f), FRotator(0.f, 160.f, 0.f), false);
		SpawnFleetShip(FName(TEXT("lancer")),  EShipFaction::Terran, FVector( 2000.f,   5500.f, 0.f), FRotator(0.f, 155.f, 0.f), false);
		SpawnFleetShip(FName(TEXT("lancer")),  EShipFaction::Terran, FVector(36000.f, -15000.f, 0.f), FRotator(0.f, 155.f, 0.f), false);
		SpawnFleetShip(FName(TEXT("corsair")), EShipFaction::Terran, FVector( -500.f,  -6000.f, 0.f), FRotator(0.f, 150.f, 0.f), false);
		SpawnFleetShip(FName(TEXT("corsair")), EShipFaction::Terran, FVector(14000.f, -21000.f, 0.f), FRotator(0.f, 150.f, 0.f), false);
		SpawnFleetShip(FName(TEXT("bulwark")), EShipFaction::Terran, FVector( 7500.f,  14500.f, 0.f), FRotator(0.f, 165.f, 0.f), false);
		SpawnFleetShip(FName(TEXT("bulwark")), EShipFaction::Terran, FVector(20000.f, -30000.f, 0.f), FRotator(0.f, 145.f, 0.f), false);
		SpawnFleetShip(FName(TEXT("hornet")),  EShipFaction::Terran, FVector( -500.f,   1000.f, 0.f), FRotator(0.f, 155.f, 0.f), false);
		SpawnFleetShip(FName(TEXT("hornet")),  EShipFaction::Terran, FVector(11500.f,  -9500.f, 0.f), FRotator(0.f, 155.f, 0.f), false);

		// Katuri Grand Armada.
		const TArray<TPair<FName, FVector>> Armada = {
			{ FName(TEXT("chrysalis")), BaseLocation + FVector(-8500.f,  5500.f, 0.f) },
			{ FName(TEXT("manta")),     BaseLocation + FVector( 1500.f, -7500.f, 0.f) },
			{ FName(TEXT("nautilus")),  BaseLocation + FVector( 2500.f,  9500.f, 0.f) },
			{ FName(TEXT("nautilus")),  BaseLocation + FVector( 2500.f,   500.f, 0.f) },
			{ FName(TEXT("sickle")),    BaseLocation + FVector( 8500.f, -4500.f, 0.f) },
			{ FName(TEXT("talon")),     BaseLocation + FVector( 9000.f,  4500.f, 0.f) },
			{ FName(TEXT("scarab")),    BaseLocation + FVector(12000.f, -9500.f, 0.f) },
			{ FName(TEXT("scarab")),    BaseLocation + FVector(12000.f,   500.f, 0.f) },
		};
		InitialAllies = Armada.Num();
		for (const auto& Entry : Armada)
		{
			if (AAIShip* Ally = SpawnFleetShip(Entry.Key, EShipFaction::Katuri, Entry.Value, FRotator(0.f, -24.f, 0.f), false, true))
			{
				Ally->Behavior = EAIBehavior::Combat;
			}
		}
		if (AFighterPawn* Player = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0)))
		{
			Player->ResetFlightState(FTransform(FRotator(0.f, -24.f, 0.f), BaseLocation + FVector(12500.f, -4500.f, 0.f)));
			Player->HullMesh->SetVisibility(true, true);
		}
		if (bStartCombatPhase) Phase = EMissionPhase::CombatWave1;
		WaveTime = 0.f;
		CaptionTitle = TEXT("APOCALYPSE NOW");
		CaptionBody = TEXT("Only complete destruction of Earth's defenses is acceptable!");
		ObjectiveText = TEXT("Destroy Earth Fortress, Outpost & Home Fleet");
	}
	CombatTitle = CaptionTitle;
	CombatBody = CaptionBody;
}

void AMissionOneDirector::StartM1Wave(int32 WaveNumber, bool bSetPhase)
{
	WaveTime = 0.f;
	auto SpawnArc = [this](FName Key, int32 Count, float Dist, float CenterAngleDeg, float SpreadDeg)
	{
		for (int32 i = 0; i < Count; ++i)
		{
			const float T = Count > 1 ? (static_cast<float>(i) / (Count - 1) - 0.5f) : 0.f;
			const float Angle = FMath::DegreesToRadians(CenterAngleDeg + T * SpreadDeg);
			const FVector Dir(FMath::Cos(Angle), FMath::Sin(Angle), 0.f);
			FVector Loc = BaseLocation + Dir * Dist;
			// A pilot chasing the previous wing may be far ahead of the base.
			if (APawn* Pilot = UGameplayStatics::GetPlayerPawn(GetWorld(), 0))
			{
				const double Ahead = FVector::DotProduct(Pilot->GetActorLocation() - BaseLocation, Dir);
				Loc = BaseLocation + Dir * FMath::Max(double(Dist), Ahead + 44500.0);
			}
			SpawnFleetShip(Key, EShipFaction::Terran, Loc, FRotator(0.f, (BaseLocation - Loc).Rotation().Yaw, 0.f), false);
		}
	};

	if (WaveNumber == 1)
	{
		if (bSetPhase) Phase = EMissionPhase::CombatWave1;
		CaptionTitle = TEXT("WAVE 1 / 3");
		CaptionBody = TEXT("Darts inbound. Strafe with Q / E to evade green pulses.");
		ObjectiveText = TEXT("Keep one ally alive · Defeat the Darts (1/3)");
		SpawnArc(FName(TEXT("dart")), 6, 62500.f, 0.f, 40.f);
	}
	else if (WaveNumber == 2)
	{
		if (bSetPhase) Phase = EMissionPhase::CombatWave2;
		CaptionTitle = TEXT("WAVE 2 / 3");
		CaptionBody = TEXT("Hornets carry pink seekers. Boost across their path to break lock.");
		ObjectiveText = TEXT("Defend Sirius Prime (Wave 2/3)");
		SpawnArc(FName(TEXT("kestrel")), 5, 66000.f, -15.f, 48.f);
		SpawnArc(FName(TEXT("hornet")),  2, 69500.f,  25.f, 24.f);
	}
	else
	{
		if (bSetPhase) Phase = EMissionPhase::CombatWave3;
		CaptionTitle = TEXT("WAVE 3 / 3  —  FINAL ASSAULT");
		CaptionBody = TEXT("Anvil bombers inbound. Watch for accelerating rockets.");
		ObjectiveText = TEXT("Destroy final Terran wave (Wave 3/3)");
		SpawnArc(FName(TEXT("anvil")),   4, 68000.f,  8.f, 38.f);
		SpawnArc(FName(TEXT("corsair")), 3, 71500.f, -20.f, 32.f);
	}
	if (bSetPhase && !bSelfReviewMode)
	{
		if (USoundBase* Sfx = LoadObject<USoundBase>(nullptr, TEXT("/Game/Audio/SFX_WaveAlert.SFX_WaveAlert")))
		{
			UGameplayStatics::PlaySound2D(GetWorld(), Sfx, 0.36f);
		}
	}
}

void AMissionOneDirector::StartM2Wave(int32 WaveNumber, bool bSetPhase)
{
	WaveTime = 0.f;
	auto SpawnFar = [this](FName Key, int32 Count, const FVector& Center, float SpreadY)
	{
		for (int32 i = 0; i < Count; ++i)
		{
			const float T = Count > 1 ? (static_cast<float>(i) / (Count - 1) - 0.5f) * 2.f : 0.f;
			const FVector Loc = Center + FVector(FMath::FRandRange(-2000.f, 2000.f), T * SpreadY, 0.f);
			SpawnFleetShip(Key, EShipFaction::Terran, Loc, FRotator(0.f, (FMath::Lerp(BaseLocation, JumpPointLocation, 0.4f) - Loc).Rotation().Yaw, 0.f), false);
		}
	};

	if (WaveNumber == 1)
	{
		if (bSetPhase) Phase = EMissionPhase::CombatWave1;
		CaptionTitle = TEXT("ESCORT TO JUMP POINT");
		CaptionBody = TEXT("One ship must jump. Clear all three waves.");
		ObjectiveText = TEXT("Escort allies to the Jump Point (Wave 1/3)");
		SpawnFar(FName(TEXT("hornet")), 3, FVector(28000.f, -28000.f, 0.f), 5500.f);
		SpawnFar(FName(TEXT("dart")),   4, FVector(20000.f,  36000.f, 0.f), 6500.f);
	}
	else if (WaveNumber == 2)
	{
		if (bSetPhase) Phase = EMissionPhase::CombatWave2;
		CaptionTitle = TEXT("WAVE 2 / 3");
		CaptionBody = TEXT("Heavy bomber squadron trying to cut off the Jump Point!");
		ObjectiveText = TEXT("Protect the convoy · Hold the corridor (2/3)");
		SpawnFar(FName(TEXT("anvil")),   4, FVector(42000.f, -24000.f, 0.f), 6500.f);
		SpawnFar(FName(TEXT("kestrel")), 3, FVector(12000.f,  42000.f, 0.f), 6000.f);
	}
	else
	{
		if (bSetPhase) Phase = EMissionPhase::CombatWave3;
		CaptionTitle = TEXT("WAVE 3 / 3");
		CaptionBody = TEXT("Final Terran interceptors jumping into sector!");
		ObjectiveText = TEXT("Cover the convoy and clear the raiders (3/3)");
		SpawnFar(FName(TEXT("corsair")), 4, FVector(46000.f, -14000.f, 0.f), 7000.f);
		SpawnFar(FName(TEXT("hornet")),  3, FVector(22000.f,  44000.f, 0.f), 6500.f);
	}
	if (bSetPhase && !bSelfReviewMode)
	{
		if (USoundBase* Sfx = LoadObject<USoundBase>(nullptr, TEXT("/Game/Audio/SFX_WaveAlert.SFX_WaveAlert")))
		{
			UGameplayStatics::PlaySound2D(GetWorld(), Sfx, 0.36f);
		}
	}
}

void AMissionOneDirector::StartM4Wave(int32 WaveNumber, bool bSetPhase)
{
	WaveTime = 0.f;
	auto SpawnAtlas = [this](int32 Count, float StartX, float CenterY, float SpreadY)
	{
		for (int32 i = 0; i < Count; ++i)
		{
			const float T = Count > 1 ? (static_cast<float>(i) / (Count - 1) - 0.5f) * 2.f : 0.f;
			const FVector Loc(StartX + FMath::FRandRange(-2000.f, 2000.f), CenterY + T * SpreadY, 0.f);
			const FRotator Facing(0.f, (JumpPointLocation - Loc).Rotation().Yaw, 0.f);
			if (AAIShip* Tr = SpawnFleetShip(FName(TEXT("atlas")), EShipFaction::Terran, Loc, Facing, false, false, TEXT("Terran Transport")))
			{
				Tr->Behavior = EAIBehavior::TransportRun;
				Tr->JumpPointLocation = JumpPointLocation;
			}
		}
	};
	auto SpawnEscorts = [this](FName Key, int32 Count, float StartX, float CenterY, float SpreadY)
	{
		for (int32 i = 0; i < Count; ++i)
		{
			const float T = Count > 1 ? (static_cast<float>(i) / (Count - 1) - 0.5f) * 2.f : 0.f;
			const FVector Loc(StartX, CenterY + T * SpreadY, 0.f);
			SpawnFleetShip(Key, EShipFaction::Terran, Loc, FRotator(0.f, (FMath::Lerp(BaseLocation, JumpPointLocation, 0.4f) - Loc).Rotation().Yaw, 0.f), false);
		}
	};

	if (WaveNumber == 1)
	{
		if (bSetPhase) Phase = EMissionPhase::CombatWave1;
		CaptionTitle = TEXT("TRANSPORT CONVOY 1 / 3");
		CaptionBody = TEXT("Destroy every Atlas transport before it reaches the Jump Point!");
		ObjectiveText = TEXT("Intercept all Terran transports (1/3)");
		SpawnAtlas(3, -30000.f, -14000.f, 9000.f);
		SpawnEscorts(FName(TEXT("dart")), 3, -24000.f, -18000.f, 8000.f);
		SpawnEscorts(FName(TEXT("kestrel")), 2, -26000.f, -4000.f, 6000.f);
	}
	else if (WaveNumber == 2)
	{
		if (bSetPhase) Phase = EMissionPhase::CombatWave2;
		CaptionTitle = TEXT("TRANSPORT CONVOY 2 / 3");
		CaptionBody = TEXT("Second Terran resupply group jumping into the corridor!");
		ObjectiveText = TEXT("Block the Jump Point (Convoy 2/3)");
		SpawnAtlas(3, -32000.f, 12000.f, 9500.f);
		SpawnEscorts(FName(TEXT("kestrel")), 3, -25000.f, 8000.f, 7500.f);
		SpawnEscorts(FName(TEXT("hornet")), 2, -27000.f, 20000.f, 6000.f);
	}
	else
	{
		if (bSetPhase) Phase = EMissionPhase::CombatWave3;
		CaptionTitle = TEXT("TRANSPORT CONVOY 3 / 3  —  FINAL");
		CaptionBody = TEXT("Last Terran transports making a desperate dash!");
		ObjectiveText = TEXT("Stop the final transports (3/3)");
		SpawnAtlas(4, -34000.f, 0.f, 13000.f);
		SpawnEscorts(FName(TEXT("hornet")), 3, -26000.f, -8000.f, 8500.f);
		SpawnEscorts(FName(TEXT("corsair")), 2, -28000.f, 12000.f, 7000.f);
	}
	if (bSetPhase && !bSelfReviewMode)
	{
		if (USoundBase* Sfx = LoadObject<USoundBase>(nullptr, TEXT("/Game/Audio/SFX_WaveAlert.SFX_WaveAlert")))
		{
			UGameplayStatics::PlaySound2D(GetWorld(), Sfx, 0.36f);
		}
	}
}

void AMissionOneDirector::StartM5Wave(int32 WaveNumber, bool bSetPhase)
{
	WaveTime = 0.f;
	auto SpawnArc = [this](FName Key, int32 Count, float Dist, float CenterAngleDeg, float SpreadDeg)
	{
		for (int32 i = 0; i < Count; ++i)
		{
			const float T = Count > 1 ? (static_cast<float>(i) / (Count - 1) - 0.5f) : 0.f;
			const float Angle = FMath::DegreesToRadians(CenterAngleDeg + T * SpreadDeg);
			const FVector Loc = BaseLocation + FVector(FMath::Cos(Angle) * Dist, FMath::Sin(Angle) * Dist, 0.f);
			SpawnFleetShip(Key, EShipFaction::Terran, Loc, FRotator(0.f, (BaseLocation - Loc).Rotation().Yaw, 0.f), false);
		}
	};

	if (WaveNumber == 1)
	{
		if (bSetPhase) Phase = EMissionPhase::CombatWave1;
		CaptionTitle = TEXT("SIEGE LINES  —  WAVE 1 / 3");
		CaptionBody = TEXT("Terran patrol wings closing on our Wolf 359 staging point!");
		ObjectiveText = TEXT("Break the Terran siege patrol (1/3)");
		SpawnArc(FName(TEXT("corsair")), 2, 44000.f, -12.f, 24.f);
		SpawnArc(FName(TEXT("hornet")),  2, 46000.f,  18.f, 22.f);
		SpawnArc(FName(TEXT("kestrel")), 2, 48000.f,   0.f, 30.f);
		SpawnArc(FName(TEXT("anvil")),   2, 50000.f, -26.f, 18.f);
	}
	else if (WaveNumber == 2)
	{
		if (bSetPhase) Phase = EMissionPhase::CombatWave2;
		CaptionTitle = TEXT("WAVE 2 / 3  —  HEAVY FIGHTERS");
		CaptionBody = TEXT("Bulwark heavy strike wing inbound!");
		ObjectiveText = TEXT("Hold the siege line (2/3)");
		SpawnArc(FName(TEXT("bulwark")), 4, 46000.f,  10.f, 38.f);
		SpawnArc(FName(TEXT("corsair")), 3, 50000.f, -18.f, 34.f);
	}
	else
	{
		if (bSetPhase) Phase = EMissionPhase::CombatWave3;
		CaptionTitle = TEXT("WAVE 3 / 3  —  DESTROYER LINE");
		CaptionBody = TEXT("United Fleet Lancer destroyers entering Wolf 359!");
		ObjectiveText = TEXT("Destroy Lancer squadron (3/3)");
		SpawnArc(FName(TEXT("lancer")),  3, 48000.f,   4.f, 32.f);
		SpawnArc(FName(TEXT("bulwark")), 3, 52000.f, -16.f, 30.f);
		SpawnArc(FName(TEXT("anvil")),   2, 54000.f,  26.f, 20.f);
	}
	if (bSetPhase && !bSelfReviewMode)
	{
		if (USoundBase* Sfx = LoadObject<USoundBase>(nullptr, TEXT("/Game/Audio/SFX_WaveAlert.SFX_WaveAlert")))
		{
			UGameplayStatics::PlaySound2D(GetWorld(), Sfx, 0.36f);
		}
	}
}

void AMissionOneDirector::StartM6Wave(int32 WaveNumber, bool bSetPhase)
{
	WaveTime = 0.f;
	auto SpawnWest = [this](FName Key, int32 Count, float Dist, float CenterAngleDeg, float SpreadDeg)
	{
		for (int32 i = 0; i < Count; ++i)
		{
			const float T = Count > 1 ? (static_cast<float>(i) / (Count - 1) - 0.5f) : 0.f;
			const float Angle = FMath::DegreesToRadians(CenterAngleDeg + T * SpreadDeg);
			const FVector Loc = BaseLocation + FVector(FMath::Cos(Angle) * Dist, FMath::Sin(Angle) * Dist, 0.f);
			SpawnFleetShip(Key, EShipFaction::Terran, Loc, FRotator(0.f, (BaseLocation - Loc).Rotation().Yaw, 0.f), false);
		}
	};

	if (WaveNumber == 1)
	{
		if (bSetPhase) Phase = EMissionPhase::CombatWave1;
		CaptionTitle = TEXT("TARYMAR SIEGE  —  WAVE 1 / 3");
		CaptionBody = TEXT("Protect the Tarymar Citadels — Terran vanguard closing!");
		ObjectiveText = TEXT("Defend Tarymar & Citadels (Wave 1/3)");
		SpawnWest(FName(TEXT("lancer")),  2, 46000.f, 175.f, 24.f);
		SpawnWest(FName(TEXT("bulwark")), 2, 48000.f, 155.f, 20.f);
		SpawnWest(FName(TEXT("corsair")), 3, 44000.f, 195.f, 28.f);
		SpawnWest(FName(TEXT("kestrel")), 2, 42000.f, 165.f, 22.f);
	}
	else if (WaveNumber == 2)
	{
		if (bSetPhase) Phase = EMissionPhase::CombatWave2;
		CaptionTitle = TEXT("WAVE 2 / 3  —  CRUISER ASSAULT");
		CaptionBody = TEXT("Halberd cruisers leading the second wave against Tarymar!");
		ObjectiveText = TEXT("Hold Tarymar Citadels (Wave 2/3)");
		SpawnWest(FName(TEXT("halberd")), 2, 48000.f, 170.f, 26.f);
		SpawnWest(FName(TEXT("lancer")),  2, 50000.f, 190.f, 22.f);
		SpawnWest(FName(TEXT("bulwark")), 3, 46000.f, 152.f, 26.f);
		SpawnWest(FName(TEXT("corsair")), 2, 44000.f, 204.f, 18.f);
	}
	else
	{
		if (bSetPhase) Phase = EMissionPhase::CombatWave3;
		CaptionTitle = TEXT("WAVE 3 / 3  —  BASTION FINAL PUSH");
		CaptionBody = TEXT("United Fleet Bastion battleships warping in!");
		ObjectiveText = TEXT("Repel the final assault on Tarymar (3/3)");
		SpawnWest(FName(TEXT("bastion")), 2, 52000.f, 176.f, 24.f);
		SpawnWest(FName(TEXT("halberd")), 2, 50000.f, 156.f, 20.f);
		SpawnWest(FName(TEXT("lancer")),  2, 50000.f, 198.f, 22.f);
		SpawnWest(FName(TEXT("bulwark")), 3, 46000.f, 180.f, 34.f);
	}
	if (bSetPhase && !bSelfReviewMode)
	{
		if (USoundBase* Sfx = LoadObject<USoundBase>(nullptr, TEXT("/Game/Audio/SFX_WaveAlert.SFX_WaveAlert")))
		{
			UGameplayStatics::PlaySound2D(GetWorld(), Sfx, 0.36f);
		}
	}
}

void AMissionOneDirector::StartM7Wave(int32 WaveNumber, bool bSetPhase)
{
	WaveTime = 0.f;
	auto SpawnRaiders = [this](FName Key, int32 Count, const FVector& Center, float SpreadX)
	{
		for (int32 i = 0; i < Count; ++i)
		{
			const float T = Count > 1 ? (static_cast<float>(i) / (Count - 1) - 0.5f) * 2.f : 0.f;
			const FVector Loc = Center + FVector(T * SpreadX, FMath::FRandRange(-2000.f, 2000.f), 0.f);
			SpawnFleetShip(Key, EShipFaction::Terran, Loc, FRotator(0.f, (FVector(0.f, 0.f, 0.f) - Loc).Rotation().Yaw, 0.f), false);
		}
	};

	if (WaveNumber == 1)
	{
		if (bSetPhase) Phase = EMissionPhase::CombatWave1;
		CaptionTitle = TEXT("STARBASE 69  —  WAVE 1 / 3");
		CaptionBody = TEXT("Protect the Nymph supply transports en route to Starbase 69!");
		ObjectiveText = TEXT("Escort 12 transports (max 6 losses) · Wave 1/3");
		SpawnRaiders(FName(TEXT("corsair")), 2, FVector( 4000.f, -36000.f, 0.f), 7500.f);
		SpawnRaiders(FName(TEXT("bulwark")), 2, FVector( 8000.f,  36000.f, 0.f), 7500.f);
		SpawnRaiders(FName(TEXT("kestrel")), 3, FVector(-8000.f,  34000.f, 0.f), 9000.f);
	}
	else if (WaveNumber == 2)
	{
		if (bSetPhase) Phase = EMissionPhase::CombatWave2;
		CaptionTitle = TEXT("WAVE 2 / 3  —  RAIDERS CLOSING");
		CaptionBody = TEXT("Bastion battleships moving to sever the Centauri supply lane!");
		ObjectiveText = TEXT("Defend convoy & Starbase 69 (Wave 2/3)");
		SpawnRaiders(FName(TEXT("bastion")), 2, FVector(12000.f, -40000.f, 0.f), 9500.f);
		SpawnRaiders(FName(TEXT("bulwark")), 2, FVector(-2000.f,  40000.f, 0.f), 8500.f);
		SpawnRaiders(FName(TEXT("corsair")), 3, FVector(18000.f,  38000.f, 0.f), 9500.f);
	}
	else
	{
		if (bSetPhase) Phase = EMissionPhase::CombatWave3;
		CaptionTitle = TEXT("WAVE 3 / 3  —  FINAL INTERCEPT");
		CaptionBody = TEXT("Heavy United Fleet task group targeting Starbase 69!");
		ObjectiveText = TEXT("Finish escorting & destroy raiders (3/3)");
		SpawnRaiders(FName(TEXT("bastion")), 2, FVector( 8000.f,  42000.f, 0.f), 10000.f);
		SpawnRaiders(FName(TEXT("halberd")), 2, FVector( 2000.f, -42000.f, 0.f), 9000.f);
		SpawnRaiders(FName(TEXT("bulwark")), 3, FVector(16000.f, -38000.f, 0.f), 9500.f);
		SpawnRaiders(FName(TEXT("kestrel")), 2, FVector(-10000.f, -36000.f, 0.f), 8000.f);
	}
	if (bSetPhase && !bSelfReviewMode)
	{
		if (USoundBase* Sfx = LoadObject<USoundBase>(nullptr, TEXT("/Game/Audio/SFX_WaveAlert.SFX_WaveAlert")))
		{
			UGameplayStatics::PlaySound2D(GetWorld(), Sfx, 0.36f);
		}
	}
}

void AMissionOneDirector::StartM8Wave(int32 WaveNumber, bool bSetPhase)
{
	WaveTime = 0.f;
	auto SpawnEast = [this](FName Key, int32 Count, float Dist, float CenterAngleDeg, float SpreadDeg)
	{
		for (int32 i = 0; i < Count; ++i)
		{
			const float T = Count > 1 ? (static_cast<float>(i) / (Count - 1) - 0.5f) : 0.f;
			const float Angle = FMath::DegreesToRadians(CenterAngleDeg + T * SpreadDeg);
			const FVector Loc = FVector(FMath::Cos(Angle) * Dist, FMath::Sin(Angle) * Dist, 0.f);
			SpawnFleetShip(Key, EShipFaction::Terran, Loc, FRotator(0.f, (BaseLocation - Loc).Rotation().Yaw, 0.f), false);
		}
	};

	if (WaveNumber == 1)
	{
		if (bSetPhase) Phase = EMissionPhase::CombatWave1;
		CaptionTitle = TEXT("CARRIER BATTLE  —  WAVE 1 / 3");
		CaptionBody = TEXT("Terran Haven carrier task force detected over Saturn's rings!");
		ObjectiveText = TEXT("Destroy Terran carrier task force (1/3)");
		SpawnEast(FName(TEXT("haven")),   1, 32000.f,   0.f,  0.f);
		SpawnEast(FName(TEXT("halberd")), 1, 30000.f,  18.f,  0.f);
		SpawnEast(FName(TEXT("corsair")), 3, 28000.f, -14.f, 28.f);
		SpawnEast(FName(TEXT("kestrel")), 2, 26000.f,  22.f, 20.f);
	}
	else if (WaveNumber == 2)
	{
		if (bSetPhase) Phase = EMissionPhase::CombatWave2;
		CaptionTitle = TEXT("WAVE 2 / 3  —  CARRIER REINFORCEMENTS");
		CaptionBody = TEXT("Second Haven carrier & Bastion battleship jumping in!");
		ObjectiveText = TEXT("Destroy Terran carrier group (2/3)");
		SpawnEast(FName(TEXT("haven")),   1, 38000.f, -18.f,  0.f);
		SpawnEast(FName(TEXT("bastion")), 1, 36000.f,  16.f,  0.f);
		SpawnEast(FName(TEXT("halberd")), 2, 34000.f,   4.f, 24.f);
		SpawnEast(FName(TEXT("corsair")), 3, 32000.f, -24.f, 30.f);
	}
	else
	{
		if (bSetPhase) Phase = EMissionPhase::CombatWave3;
		CaptionTitle = TEXT("WAVE 3 / 3  —  SATURN FINAL CLASH");
		CaptionBody = TEXT("Full United Fleet carrier armada committed!");
		ObjectiveText = TEXT("Shatter Saturn carrier fleet (3/3)");
		SpawnEast(FName(TEXT("haven")),   2, 42000.f,   0.f, 32.f);
		SpawnEast(FName(TEXT("bastion")), 2, 40000.f,  12.f, 28.f);
		SpawnEast(FName(TEXT("halberd")), 2, 38000.f, -14.f, 24.f);
		SpawnEast(FName(TEXT("kestrel")), 2, 36000.f,   8.f, 34.f);
	}
	if (bSetPhase && !bSelfReviewMode)
	{
		if (USoundBase* Sfx = LoadObject<USoundBase>(nullptr, TEXT("/Game/Audio/SFX_WaveAlert.SFX_WaveAlert")))
		{
			UGameplayStatics::PlaySound2D(GetWorld(), Sfx, 0.36f);
		}
	}
}

void AMissionOneDirector::StartM9Reinforcements()
{
	Phase = EMissionPhase::CombatWave2;
	WaveTime = 0.f;
	CaptionTitle = TEXT("MARS GARRISON REINFORCED");
	CaptionBody = TEXT("United Fleet reserve ships emerging from behind Mars!");
	ObjectiveText = TEXT("Destroy all 3 Mars Outposts & reserves");
	SpawnFleetShip(FName(TEXT("halberd")), EShipFaction::Terran, FVector(46000.f, 32000.f, 0.f), FRotator(0.f, 220.f, 0.f), false);
	SpawnFleetShip(FName(TEXT("lancer")),  EShipFaction::Terran, FVector(44000.f, 24000.f, 0.f), FRotator(0.f, 215.f, 0.f), false);
	SpawnFleetShip(FName(TEXT("bulwark")), EShipFaction::Terran, FVector(42000.f, 38000.f, 0.f), FRotator(0.f, 225.f, 0.f), false);
	SpawnFleetShip(FName(TEXT("bulwark")), EShipFaction::Terran, FVector(40000.f, 18000.f, 0.f), FRotator(0.f, 210.f, 0.f), false);
	SpawnFleetShip(FName(TEXT("corsair")), EShipFaction::Terran, FVector(48000.f, 28000.f, 0.f), FRotator(0.f, 220.f, 0.f), false);
	SpawnFleetShip(FName(TEXT("corsair")), EShipFaction::Terran, FVector(38000.f, 40000.f, 0.f), FRotator(0.f, 225.f, 0.f), false);
	if (!bSelfReviewMode)
	{
		if (USoundBase* Sfx = LoadObject<USoundBase>(nullptr, TEXT("/Game/Audio/SFX_WaveAlert.SFX_WaveAlert")))
		{
			UGameplayStatics::PlaySound2D(GetWorld(), Sfx, 0.36f);
		}
	}
}

void AMissionOneDirector::StartM10Reinforcements()
{
	Phase = EMissionPhase::CombatWave2;
	WaveTime = 0.f;
	CaptionTitle = TEXT("EARTH HOME RESERVE ARRIVING");
	CaptionBody = TEXT("Final Terran capital reserves breaking over Earth's horizon!");
	ObjectiveText = TEXT("Finish Earth Fortress & Home Fleet");
	SpawnFleetShip(FName(TEXT("bastion")), EShipFaction::Terran, FVector(46000.f, -24000.f, 0.f), FRotator(0.f, 155.f, 0.f), false);
	SpawnFleetShip(FName(TEXT("halberd")), EShipFaction::Terran, FVector(44000.f, -12000.f, 0.f), FRotator(0.f, 160.f, 0.f), false);
	SpawnFleetShip(FName(TEXT("lancer")),  EShipFaction::Terran, FVector(42000.f, -30000.f, 0.f), FRotator(0.f, 150.f, 0.f), false);
	SpawnFleetShip(FName(TEXT("bulwark")), EShipFaction::Terran, FVector(40000.f,  -6000.f, 0.f), FRotator(0.f, 165.f, 0.f), false);
	SpawnFleetShip(FName(TEXT("bulwark")), EShipFaction::Terran, FVector(48000.f, -18000.f, 0.f), FRotator(0.f, 155.f, 0.f), false);
	if (!bSelfReviewMode)
	{
		if (USoundBase* Sfx = LoadObject<USoundBase>(nullptr, TEXT("/Game/Audio/SFX_WaveAlert.SFX_WaveAlert")))
		{
			UGameplayStatics::PlaySound2D(GetWorld(), Sfx, 0.36f);
		}
	}
}

void AMissionOneDirector::UpdateM1Intro(float Dt)
{
	PhaseTime += Dt;
	const float Time = PhaseTime;
	auto Ease = [Time](float Start, float End)
	{
		return FMath::SmoothStep(Start, End, Time);
	};

	// The director owns formation paths and casualties. Live weapons provide the
	// crossfire, but random shot spread cannot change the story or the timing.
	auto Stage = [this](FName Key, EShipFaction Side, FVector Position, float Yaw)
	{
		AAIShip* Ship = SpawnFleetShip(Key, Side, Position, FRotator(0.f, Yaw, 0.f), true);
		if (Ship)
		{
			Ship->SetActorTickEnabled(false);
			Ship->IncomingDamageMultiplier = 0.f;
			Ship->HomeLocation = Position;
		}
		return Ship;
	};

	if (!bFlagA)
	{
		bFlagA = true;
		for (const FVector Offset : {FVector(-9000, -18000, 0), FVector(9000, -15000, 0), FVector(6500, 17000, 0)})
		{
			Stage(TEXT("citadel"), EShipFaction::Katuri, BaseLocation + Offset, 15.f);
		}
	}
	if (Time < 5.f)
	{
		CaptionTitle = MissionTitle;
		CaptionBody = TEXT("Sirius Prime   /   Katuri homeworld");
		SetOverheadCamera(BaseLocation, FMath::Lerp(74000.f, 65000.f, Ease(0.f, 5.f)));
		return;
	}

	if (!bFlagB)
	{
		bFlagB = true;
		const TArray<FName> Fleet = {
			TEXT("lancer"), TEXT("bastion"), TEXT("bastion"), TEXT("lancer"),
			TEXT("bulwark"), TEXT("halberd"), TEXT("halberd"), TEXT("bulwark"),
			TEXT("anvil"), TEXT("corsair"), TEXT("corsair"), TEXT("anvil"),
			TEXT("dart"), TEXT("kestrel"), TEXT("kestrel"), TEXT("dart")
		};
		for (int32 I = 0; I < Fleet.Num(); ++I)
		{
			const FVector Arrival(23000 + (I / 4) * 7500, BaseLocation.Y + (I % 4 - 1.5) * 9400, 0);
			InvasionLine.Add(Stage(Fleet[I], EShipFaction::Terran, Arrival, 180.f));
		}
	}
	const float Advance = 18500.f * Ease(5.f, 19.f);
	for (int32 I = 0; I < InvasionLine.Num(); ++I)
	{
		AAIShip* Ship = InvasionLine[I].Get();
		if (!Ship || Ship->bDestroyed) continue;
		const float Retreat = Ease(28.6f, 32.f);
		Ship->SetActorLocationAndRotation(Ship->HomeLocation + FVector(24000.f * Retreat - Advance, 0, 0),
			FRotator(0, 180.f * (1.f - Ease(28.4f, 30.f)), 0));
		if (Time > 13.f && Time < 28.5f) Ship->SetActorTickEnabled(true);
		if (Time >= 28.5f) Ship->SetActorTickEnabled(false);
		if (Time >= 31.f + 0.06f * I)
		{
			ASpaceEffectActor::SpawnWarpFlash(GetWorld(), Ship->GetActorLocation(), FShipCatalog::FactionAccent(Ship->Faction), 2.f);
			Ship->Destroy();
		}
	}
	if (Time < 11.f)
	{
		CaptionTitle = TEXT("JUMP SIGNATURES DETECTED");
		CaptionBody = Time < 8.f ? TEXT("Multiple contacts in high orbit.") : TEXT("United Fleet capital ships. They're coming for Sirius Prime.");
		SetOverheadCamera(FVector(33000.f - Advance, BaseLocation.Y, 0), 68000.f - 9000.f * Ease(5.f, 11.f));
		return;
	}

	if (!bFlagC)
	{
		bFlagC = true;
		const TArray<FName> Guard = { TEXT("scarab"), TEXT("sickle"), TEXT("talon"), TEXT("scarab"),
			TEXT("sickle"), TEXT("mite"), TEXT("manta"), TEXT("nautilus") };
		for (int32 I = 0; I < Guard.Num(); ++I)
		{
			const FVector Offset = I < 6 ? FVector(8500, (I - 2.5) * 3400, 0) : FVector(2000, (I - 6.5) * 8500, 0);
			DefenseLine.Add(Stage(Guard[I], EShipFaction::Katuri, BaseLocation + Offset, 0.f));
		}
	}
	for (int32 I = 0; I < DefenseLine.Num(); ++I)
	{
		AAIShip* Ship = DefenseLine[I].Get();
		if (!Ship || Ship->bDestroyed) continue;
		Ship->SetActorLocation(Ship->HomeLocation + FVector(6100.f * Ease(11.f, 18.f), 0, 0));
		if (Time > 13.f) Ship->SetActorTickEnabled(true);
		if (Time >= 16.4f + 0.88f * I) Ship->ForceExplode();
	}
	if (Time < 24.5f)
	{
		CaptionTitle = Time < 16.f ? TEXT("SIRIUS DEFENSE WING") : TEXT("");
		if (Time < 16.f) CaptionBody = TEXT("All ships, intercept the capital line!");
		else if (Time < 19.f) CaptionBody = TEXT("We're losing the screen. Send reinforcements!");
		else if (Time < 22.f) CaptionBody = TEXT("Command, the cruisers are taking fire!");
		else CaptionBody = TEXT("Defense wing, respond. Is anyone still out there?");
		SetOverheadCamera(FVector(FMath::Lerp(-9500.f, 1400.f, Ease(11.f, 17.f)), BaseLocation.Y, 0),
			54000.f + 9000.f * Ease(11.f, 16.f) - 14000.f * Ease(17.f, 23.f));
		return;
	}

	if (!bFlagD)
	{
		bFlagD = true;
		for (int32 I = 0; I < 4; ++I)
		{
			const FVector Start(-12000, BaseLocation.Y + (I - 1.5) * 9400, 0);
			RamWing.Add(Stage(TEXT("wasp"), EShipFaction::Katuri, Start, 0.f));
		}
	}
	for (int32 I = 0; I < RamWing.Num(); ++I)
	{
		AAIShip* Ram = RamWing[I].Get();
		AAIShip* Target = InvasionLine.IsValidIndex(I) ? InvasionLine[I].Get() : nullptr;
		if (!Ram || Ram->bDestroyed || !Target) continue;
		const float Run = FMath::Clamp((Time - 24.5f - I * 0.22f) / 3.f, 0.f, 1.f);
		Ram->SetActorLocation(FMath::Lerp(Ram->HomeLocation, Target->GetActorLocation(), Run * Run));
		if (Run >= 1.f)
		{
			Ram->ForceExplode();
			Target->ForceExplode();
		}
	}
	if (Time < 33.f)
	{
		CaptionTitle = Time < 28.5f ? TEXT("KATURI RAM WING") : TEXT("UNITED FLEET WITHDRAWING");
		CaptionBody = Time < 28.5f ? TEXT("Full burn. Take out their flagships.") : TEXT("Their sacrifice bought us time to regroup.");
		SetOverheadCamera(FVector(-1800.f + 30500.f * Ease(26.f, 33.f), BaseLocation.Y, 0), 54000.f + 18000.f * Ease(28.f, 33.f));
		return;
	}
	if (!bReinforcementsReady)
	{
		bReinforcementsReady = true;
		ClearAllShips();
		SetupMissionCombat(1, false);
	}
	if (Time < 38.5f)
	{
		CaptionTitle = Time < 35.5f ? TEXT("REINFORCEMENTS ARRIVING") : TEXT("KFS VENGEANCE");
		CaptionBody = TEXT("Hold off three waves. Keep at least one allied ship alive.");
		SetOverheadCamera(BaseLocation + FVector(8000.f + 8500.f * Ease(34.f, 38.5f), 0, 0),
			FMath::Lerp(49000.f, 40000.f, Ease(34.f, 38.5f)));
		return;
	}
	FinishIntroIntoCombat();
}

void AMissionOneDirector::UpdateM2Intro(float Dt)
{
	PhaseTime += Dt;
	if (!bFlagA)
	{
		bFlagA = true;
		ClearAllShips();
		SetupMissionCombat(2, false);
	}
	if (PhaseTime < 6.5f)
	{
		CaptionTitle = PhaseTime < 3.2f ? MissionTitle : TEXT("ADDITIONAL REINFORCEMENTS");
		CaptionBody = PhaseTime < 3.2f
			? FString::Printf(TEXT("Sirius Prime secured. %d ships returning to formation."), ReturningHulls.Num())
			: TEXT("Form up on the cruiser. We have a route through their lines.");
		SetOverheadCamera(BaseLocation + FVector(1500.f, 0.f, 0.f),
			FMath::Lerp(68000.f, 56000.f, FMath::SmoothStep(0.f, 6.5f, PhaseTime)));
		return;
	}
	if (PhaseTime < 11.5f)
	{
		CaptionTitle = TEXT("ESCORT TO JUMP POINT");
		CaptionBody = TEXT("Get at least one ship through the gate and clear all three waves.");
		const float Pan = FMath::SmoothStep(6.5f, 10.5f, PhaseTime);
		SetOverheadCamera(FMath::Lerp(BaseLocation + FVector(1500.f, 0.f, 0.f), JumpPointLocation, Pan),
			56000.f - 19000.f * Pan + 18000.f * FMath::Sin(PI * Pan));
		return;
	}
	FinishIntroIntoCombat();
}

void AMissionOneDirector::UpdateM3Intro(float Dt)
{
	PhaseTime += Dt;
	const FVector OutpostPos(26000.f, 12000.f, 0.f);

	if (!bFlagA)
	{
		bFlagA = true;
		SetupMissionCombat(3, false);
	}
	if (PhaseTime < 5.5f)
	{
		CaptionTitle = MissionTitle;
		CaptionBody = TEXT("The outpost controls the border. We need that route open.");
		SetOverheadCamera(OutpostPos + FVector(-3500, 0, 0), FMath::Lerp(56000.f, 40000.f, FMath::SmoothStep(0.f, 5.5f, PhaseTime)));
		return;
	}
	if (PhaseTime < 10.5f)
	{
		CaptionTitle = TEXT("JUMP SIGNATURES DETECTED");
		CaptionBody = TEXT("Two reinforcement groups are converging on the outpost.");
		const float Pan = FMath::SmoothStep(6.f, 10.5f, PhaseTime);
		SetOverheadCamera(FMath::Lerp(FVector(46000, -20000, 0), FVector(39500, -9000, 0), Pan), 30000.f + 42000.f * Pan);
		return;
	}
	if (PhaseTime < 15.f)
	{
		CaptionTitle = TEXT("KATURI ASSAULT GROUP");
		CaptionBody = FString::Printf(TEXT("%d veterans and five reinforcements. Keep at least one ship alive."), ReturningHulls.Num());
		const float Pan = FMath::SmoothStep(12.f, 15.f, PhaseTime);
		SetOverheadCamera(BaseLocation + FVector(6800.f + 800.f * Pan, 3000.f, 0), 82000.f - 42000.f * Pan);
		return;
	}
	FinishIntroIntoCombat();
}

void AMissionOneDirector::UpdateM4Intro(float Dt)
{
	PhaseTime += Dt;
	if (!bFlagA && PhaseTime >= 0.3f)
	{
		bFlagA = true;
		ClearAllShips();
		SetupMissionCombat(4, false);
	}
	if (PhaseTime < 5.0f)
	{
		CaptionTitle = MissionTitle;
		CaptionBody = TEXT("Entering the Wolf 359 System — Terran supply lane ahead.");
		SetOverheadCamera(BaseLocation, 56000.f);
		return;
	}
	if (PhaseTime < 10.0f)
	{
		CaptionTitle = TEXT("TRANSPORT ALLEY");
		CaptionBody = TEXT("Prevent the Terran transports from reaching the Jump Point!\nEvery last transport must be destroyed.");
		SetOverheadCamera(FMath::Lerp(BaseLocation, JumpPointLocation, (PhaseTime - 5.0f) / 5.0f), 64000.f);
		return;
	}
	FinishIntroIntoCombat();
}

void AMissionOneDirector::UpdateM5Intro(float Dt)
{
	PhaseTime += Dt;
	if (!bFlagA && PhaseTime >= 0.3f)
	{
		bFlagA = true;
		ClearAllShips();
		SetupMissionCombat(5, false);
	}
	if (PhaseTime < 4.8f)
	{
		CaptionTitle = MissionTitle;
		CaptionBody = TEXT("The Terrans have detected our strike group in Wolf 359.");
		SetOverheadCamera(BaseLocation, 54000.f);
		return;
	}
	if (PhaseTime < 9.2f)
	{
		CaptionTitle = TEXT("HOLD THE LINE");
		CaptionBody = TEXT("Destroy all incoming enemies. At least one allied ship must survive!");
		SetOverheadCamera(BaseLocation + FVector(12000.f, 0.f, 0.f), 62000.f);
		return;
	}
	FinishIntroIntoCombat();
}

void AMissionOneDirector::UpdateM6Intro(float Dt)
{
	PhaseTime += Dt;
	if (!bFlagA && PhaseTime >= 0.3f)
	{
		bFlagA = true;
		ClearAllShips();
		SetupMissionCombat(6, false);
	}
	if (PhaseTime < 5.2f)
	{
		CaptionTitle = MissionTitle;
		CaptionBody = TEXT("Tarymar  ·  Wolf 359 System Main World");
		SetOverheadCamera(BaseLocation, 62000.f);
		return;
	}
	if (PhaseTime < 10.4f)
	{
		CaptionTitle = TEXT("TARYMAR CANNOT FALL");
		CaptionBody = TEXT("Hold off the United Fleet advance!\nProtect the ships and orbital Citadels.");
		SetOverheadCamera(BaseLocation + FVector(-14000.f, 0.f, 0.f), 68000.f);
		return;
	}
	FinishIntroIntoCombat();
}

void AMissionOneDirector::UpdateM7Intro(float Dt)
{
	PhaseTime += Dt;
	if (!bFlagA && PhaseTime >= 0.3f)
	{
		bFlagA = true;
		ClearAllShips();
		SetupMissionCombat(7, false);
	}
	if (PhaseTime < 5.2f)
	{
		CaptionTitle = MissionTitle;
		CaptionBody = TEXT("Starbase 69 in the Centauri System must be resupplied.");
		SetOverheadCamera(JumpPointLocation, 60000.f);
		return;
	}
	if (PhaseTime < 10.4f)
	{
		CaptionTitle = TEXT("RESUPPLY CONVOY");
		CaptionBody = TEXT("Protect the 12 Nymph transports.\nAt most 6 transports can be lost!");
		SetOverheadCamera(FMath::Lerp(JumpPointLocation, BaseLocation, (PhaseTime - 5.2f) / 5.2f), 64000.f);
		return;
	}
	FinishIntroIntoCombat();
}

void AMissionOneDirector::UpdateM8Intro(float Dt)
{
	PhaseTime += Dt;
	if (!bFlagA && PhaseTime >= 0.3f)
	{
		bFlagA = true;
		ClearAllShips();
		SetupMissionCombat(8, false);
	}
	if (PhaseTime < 5.0f)
	{
		CaptionTitle = MissionTitle;
		CaptionBody = TEXT("The day of our revenge begins — assault on the Terran Home System!");
		SetOverheadCamera(BaseLocation + FVector(12000.f, 0.f, 0.f), 68000.f);
		return;
	}
	if (PhaseTime < 10.2f)
	{
		CaptionTitle = TEXT("SATURN ORBIT");
		CaptionBody = TEXT("Jump in outside Saturn's rings and destroy their carrier forces!");
		SetOverheadCamera(FVector(0.f, 0.f, 0.f), 74000.f);
		return;
	}
	FinishIntroIntoCombat();
}

void AMissionOneDirector::UpdateM9Intro(float Dt)
{
	PhaseTime += Dt;
	if (!bFlagA && PhaseTime >= 0.3f)
	{
		bFlagA = true;
		ClearAllShips();
		SetupMissionCombat(9, false);
	}
	if (PhaseTime < 5.2f)
	{
		CaptionTitle = MissionTitle;
		CaptionBody = TEXT("The United Fleet pulled back, leaving Mars defended by 3 Outposts.");
		SetOverheadCamera(FVector(20000.f, 12000.f, 0.f), 68000.f);
		return;
	}
	if (PhaseTime < 10.2f)
	{
		CaptionTitle = TEXT("TAKE MARS BEFORE EARTH");
		CaptionBody = TEXT("Destroy all 3 Terran Outposts and United Fleet forces!");
		SetOverheadCamera(BaseLocation + FVector(10000.f, 5000.f, 0.f), 60000.f);
		return;
	}
	FinishIntroIntoCombat();
}

void AMissionOneDirector::UpdateM10Intro(float Dt)
{
	PhaseTime += Dt;
	if (!bFlagA && PhaseTime >= 0.3f)
	{
		bFlagA = true;
		ClearAllShips();
		SetupMissionCombat(10, false);
	}
	if (PhaseTime < 5.5f)
	{
		CaptionTitle = MissionTitle;
		CaptionBody = TEXT("The time to exact our revenge upon Earth has arrived.");
		SetOverheadCamera(FVector(18000.f, -10000.f, 0.f), 68000.f);
		return;
	}
	if (PhaseTime < 11.0f)
	{
		CaptionTitle = TEXT("DESTROY THE EARTH FORTRESS");
		CaptionBody = TEXT("Only their complete and utter destruction is acceptable!");
		SetOverheadCamera(BaseLocation + FVector(10000.f, -4000.f, 0.f), 62000.f);
		return;
	}
	FinishIntroIntoCombat();
}

void AMissionOneDirector::UpdateM10Finale(float Dt)
{
	PhaseTime += Dt;
	const FVector EarthFocus(18000.f, -9000.f, 0.f);

	if (!bFlagA)
	{
		bFlagA = true;
		ClearAllShips();
		const TArray<FName> VictorFleet = {
			TEXT("chrysalis"), TEXT("manta"), TEXT("nautilus"), TEXT("nautilus"),
			TEXT("sickle"), TEXT("talon"), TEXT("scarab"), TEXT("scarab"),
		};
		for (int32 i = 0; i < VictorFleet.Num(); ++i)
		{
			const float Angle = FMath::DegreesToRadians(i * (360.f / VictorFleet.Num()));
			const FVector Loc = EarthFocus + FVector(FMath::Cos(Angle) * 18500.f, FMath::Sin(Angle) * 18500.f, 0.f);
			SpawnFleetShip(VictorFleet[i], EShipFaction::Katuri, Loc,
			               FRotator(0.f, (EarthFocus - Loc).Rotation().Yaw, 0.f), true);
		}
		if (AFighterPawn* Player = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0)))
		{
			Player->HullMesh->SetVisibility(false, true);
		}
	}

	if (PhaseTime < 5.5f)
	{
		CaptionTitle = TEXT("APOCALYPSE NOW  —  EARTH IS DEFENSELESS");
		CaptionBody = TEXT("The Terrans will now pay for devastating our homeworld!");
		SetOverheadCamera(EarthFocus, 56000.f);
		return;
	}

	if (PhaseTime < 12.5f)
	{
		FinaleExplosionTimer -= Dt;
		if (FinaleExplosionTimer <= 0.f)
		{
			FinaleExplosionTimer = 0.65f;
			const float Ang = FMath::FRandRange(0.f, 2.f * PI);
			const float Rad = FMath::FRandRange(4000.f, 16500.f);
			const FVector BoomPos = EarthFocus + FVector(FMath::Cos(Ang) * Rad, FMath::Sin(Ang) * Rad, 0.f);
			ASpaceEffectActor::SpawnExplosion(GetWorld(), BoomPos, FMath::FRandRange(4.2f, 6.8f));
		}
		if (!bFlagB && PhaseTime >= 8.5f)
		{
			bFlagB = true;
			for (const auto& Ptr : CutsceneShips)
			{
				if (AAIShip* S = Ptr.Get())
				{
					if (!S->bDestroyed) S->TriggerWarpOut();
				}
			}
		}
		CaptionTitle = PhaseTime >= 8.5f ? TEXT("ALL SHIPS LEAVE IMMEDIATELY") : TEXT("ORBITAL BOMBARDMENT");
		CaptionBody = PhaseTime >= 8.5f
			? TEXT("Breaking orbit before the core cascades!")
			: TEXT("Chain-reaction detonations tearing across the Terran homeworld.");
		SetOverheadCamera(EarthFocus, 64000.f);
		return;
	}

	if (PhaseTime < 20.5f)
	{
		CaptionTitle = TEXT("SUCH SHALL BE THE FATE FOR ALL TERRANS");
		CaptionBody = TEXT("We must now destroy the one place we could never conquer.\nOur nemesis... Apocalypse Outpost.");
		SetOverheadCamera(EarthFocus, 72000.f);
		return;
	}

	CaptionTitle = TEXT("COMING NEXT TO THE REALSPACE SAGA");
	CaptionBody = TEXT("Realspace 3  —  Apocalypse Returns\nPress R to Replay or 1-9, 0 for any Mission.");
	SetOverheadCamera(EarthFocus, 76000.f);
}

void AMissionOneDirector::UpdateCombat(float Dt)
{
	WaveTime += Dt;

	const int32 AliveAllies = GetAliveAlliesCount();
	const int32 Hostiles = GetAliveHostilesCount();

	if (CurrentMission == 2)
	{
		DispatchTimer -= Dt;
		if (DispatchTimer <= 0.f && DispatchedCount < AlliedShips.Num())
		{
			if (AAIShip* Ally = AlliedShips[DispatchedCount].Get())
			{
				if (!Ally->bDestroyed && !Ally->bEscaped)
				{
					Ally->Behavior = EAIBehavior::EscortToJump;
				}
			}
			DispatchedCount++;
			DispatchTimer = FMath::Min(4.f, 21.f / FMath::Max(1, InitialAllies - 1));
		}
		if (AliveAllies + EscapedAllies <= 0)
		{
			EnterEndPhase(EMissionPhase::Defeat, TEXT("OBJECTIVES FAILED"), TEXT("All allied ships were lost. Press R to Retry."));
			return;
		}
		if (AliveAllies == 0 && EscapedAllies > 0 && !bAllEscapedNotice)
		{
			bAllEscapedNotice = true;
			CaptionTitle = TEXT("CONVOY THROUGH THE GATE");
			CaptionBody = TEXT("Destroy all remaining enemies!");
			ObjectiveText = TEXT("Destroy remaining Terran raiders");
		}
		if (Phase == EMissionPhase::CombatWave3 && Hostiles == 0 && AliveAllies > 0 && !bAlmostClearShown)
		{
			bAlmostClearShown = true;
			CaptionTitle = TEXT("CORRIDOR SECURE");
			CaptionBody = TEXT("Convoy accelerating to the gate.");
			ObjectiveText = TEXT("Cover the last ships through the gate");
			for (const auto& Ptr : AlliedShips)
			{
				if (AAIShip* Ally = Ptr.Get()) Ally->bClearToJump = true;
			}
		}
		if (Phase == EMissionPhase::CombatWave1 && WaveTime >= 16.f && (Hostiles <= 2 || WaveTime >= 30.f)) StartM2Wave(2);
		else if (Phase == EMissionPhase::CombatWave2 && WaveTime >= 17.f && (Hostiles <= 2 || WaveTime >= 33.f)) StartM2Wave(3);
		else if (Phase == EMissionPhase::CombatWave3 && AliveAllies == 0 && EscapedAllies > 0 && Hostiles <= 0)
		{
			EnterEndPhase(EMissionPhase::Victory, TEXT("ALL CLEAR  —  MISSION 2 COMPLETE"),
			              TEXT("Press SPACE for Mission 3: System's Edge (or R to Replay)."));
		}
		return;
	}

	if (CurrentMission == 4)
	{
		if (TransportsEscaped > 0)
		{
			EnterEndPhase(EMissionPhase::Defeat, TEXT("OBJECTIVES FAILED"),
			              TEXT("An Enemy Transport Has Escaped! Press R to Retry."));
			return;
		}
		if (AliveAllies <= 0)
		{
			EnterEndPhase(EMissionPhase::Defeat, TEXT("OBJECTIVES FAILED"),
			              TEXT("Your ships have been destroyed. Press R to Retry."));
			return;
		}
		if (Phase == EMissionPhase::CombatWave1 && (Hostiles <= 1 || WaveTime >= 42.f)) StartM4Wave(2);
		else if (Phase == EMissionPhase::CombatWave2 && (Hostiles <= 1 || WaveTime >= 46.f)) StartM4Wave(3);
		else if (Phase == EMissionPhase::CombatWave3 && Hostiles <= 0)
		{
			EnterEndPhase(EMissionPhase::Victory, TEXT("ALL CLEAR  —  TRANSPORT ALLEY SEALED"),
			              TEXT("Press SPACE for Mission 5: Siege Lines (or R to Replay)."));
		}
		return;
	}

	if (CurrentMission == 7)
	{
		if (SuppliesLost > MaxSuppliesLost)
		{
			EnterEndPhase(EMissionPhase::Defeat, TEXT("OBJECTIVES FAILED"),
			              TEXT("Too Many Transports Have Been Lost! Press R to Retry."));
			return;
		}
		if (!BossOutpost.IsValid() || BossOutpost->bDestroyed)
		{
			EnterEndPhase(EMissionPhase::Defeat, TEXT("OBJECTIVES FAILED"),
			              TEXT("Starbase 69 Has Been Destroyed! Press R to Retry."));
			return;
		}
		if (DispatchedCount < SuppliesTotal)
		{
			DispatchTimer -= Dt;
			if (DispatchTimer <= 0.f)
			{
				SpawnSupplyPair();
				DispatchTimer = 12.5f;
			}
		}
		if (Phase == EMissionPhase::CombatWave1 && (Hostiles <= 2 || WaveTime >= 40.f)) StartM7Wave(2);
		else if (Phase == EMissionPhase::CombatWave2 && (Hostiles <= 2 || WaveTime >= 44.f)) StartM7Wave(3);
		else if (Phase == EMissionPhase::CombatWave3 && DispatchedCount >= SuppliesTotal &&
		         (SuppliesDelivered + SuppliesLost) >= SuppliesTotal && Hostiles <= 0)
		{
			EnterEndPhase(EMissionPhase::Victory, TEXT("ALL CLEAR  —  STARBASE 69 RESUPPLIED"),
			              TEXT("Press SPACE for Mission 8: Carrier Battle (or R to Replay)."));
		}
		return;
	}

	if (AliveAllies <= 0)
	{
		EnterEndPhase(EMissionPhase::Defeat, TEXT("OBJECTIVES FAILED"), TEXT("Your ships have been destroyed. Press R to Retry."));
		return;
	}

	if (CurrentMission == 3)
	{
		const bool bOutpostAlive = BossOutpost.IsValid() && !BossOutpost->bDestroyed;
		if (Hostiles <= 0 && !bOutpostAlive)
		{
			EnterEndPhase(EMissionPhase::Victory, TEXT("ALL CLEAR  —  SYSTEM'S EDGE SECURED"),
			              TEXT("Press SPACE for Mission 4: Transport Alley (or R to Replay)."));
		}
		else if (bOutpostAlive && Hostiles == 1)
		{
			ObjectiveText = TEXT("Destroy the outpost · Keep one ally alive");
		}
		else if (!bOutpostAlive)
		{
			ObjectiveText = TEXT("Outpost destroyed! Clear remaining escorts.");
		}
		return;
	}

	if (CurrentMission == 5 || CurrentMission == 6 || CurrentMission == 8)
	{
		auto StartWaveFn = [this](int32 W)
		{
			if (CurrentMission == 5) StartM5Wave(W);
			else if (CurrentMission == 6) StartM6Wave(W);
			else StartM8Wave(W);
		};
		if (Phase == EMissionPhase::CombatWave1 && (Hostiles <= 2 || WaveTime >= 44.f)) StartWaveFn(2);
		else if (Phase == EMissionPhase::CombatWave2 && (Hostiles <= 2 || WaveTime >= 48.f)) StartWaveFn(3);
		else if (Phase == EMissionPhase::CombatWave3 && Hostiles <= 0)
		{
			if (CurrentMission == 5)
				EnterEndPhase(EMissionPhase::Victory, TEXT("ALL CLEAR  —  SIEGE LINES BROKEN"),
				              TEXT("Press SPACE for Mission 6: Desperate Times (or R to Replay)."));
			else if (CurrentMission == 6)
				EnterEndPhase(EMissionPhase::Victory, TEXT("ALL CLEAR  —  TARYMAR SAVED"),
				              TEXT("Press SPACE for Mission 7: Starbase 69 (or R to Replay)."));
			else
				EnterEndPhase(EMissionPhase::Victory, TEXT("ALL CLEAR  —  SATURN SECURED"),
				              TEXT("Press SPACE for Mission 9: God of War (or R to Replay)."));
		}
		return;
	}

	if (CurrentMission == 9)
	{
		int32 AliveSt = 0, TotalSt = 0;
		float Pct = 0.f;
		FString Label;
		GetObjectiveStationSummary(AliveSt, TotalSt, Pct, Label);
		if (Phase == EMissionPhase::CombatWave1 && (AliveSt <= 2 || WaveTime >= 40.f))
		{
			StartM9Reinforcements();
		}
		if (Hostiles <= 0 && AliveSt == 0)
		{
			EnterEndPhase(EMissionPhase::Victory, TEXT("ALL CLEAR  —  MARS HAS FALLEN"),
			              TEXT("Press SPACE for Final Mission: Apocalypse Now (or R to Replay)."));
		}
		return;
	}

	if (CurrentMission == 10)
	{
		int32 AliveSt = 0, TotalSt = 0;
		float Pct = 0.f;
		FString Label;
		GetObjectiveStationSummary(AliveSt, TotalSt, Pct, Label);
		if (Phase == EMissionPhase::CombatWave1 && (AliveSt <= 1 || WaveTime >= 42.f))
		{
			StartM10Reinforcements();
		}
		if (Hostiles <= 0 && AliveSt == 0)
		{
			bFinaleActive = true;
			bFlagA = bFlagB = false;
			FinaleExplosionTimer = 0.4f;
			EnterEndPhase(EMissionPhase::Victory, TEXT("APOCALYPSE NOW  —  EARTH IS DEFENSELESS"),
			              TEXT("The Terrans will now pay for devastating our homeworld!"));
		}
		return;
	}

	// A clear sector buys a shield recharge window before the next approach.
	if (Phase == EMissionPhase::CombatWave1 || Phase == EMissionPhase::CombatWave2)
	{
		if (Hostiles > 0) return;
		if (DispatchTimer == 0.f)
		{
			CaptionTitle = TEXT("SECTOR CLEAR");
			CaptionBody = TEXT("Regroup with the defenders. More contacts inbound.");
		}
		DispatchTimer += Dt;
		if (DispatchTimer >= 5.f)
		{
			DispatchTimer = 0.f;
			StartM1Wave(Phase == EMissionPhase::CombatWave1 ? 2 : 3);
		}
	}
	else if (Phase == EMissionPhase::CombatWave3)
	{
		if (!bAlmostClearShown && Hostiles > 0 && Hostiles <= 3)
		{
			bAlmostClearShown = true;
			CaptionTitle = TEXT("ALMOST CLEAR!");
			CaptionBody = TEXT("Finish the last Terran raiders.");
		}
		else if (Hostiles <= 0)
		{
			EnterEndPhase(EMissionPhase::Victory, TEXT("ALL CLEAR  —  SIRIUS PRIME HOLDS"),
			              TEXT("Press SPACE for Mission 2: The Gathering (or R to Replay)."));
		}
	}
}

void AMissionOneDirector::EnterEndPhase(EMissionPhase EndPhase, const FString& Title, const FString& Body)
{
	if (CurrentMission <= 3)
	{
		for (TActorIterator<AAIShip> It(GetWorld()); It; ++It) It->SetActorTickEnabled(false);
		for (TActorIterator<AFighterProjectile> It(GetWorld()); It; ++It) It->Destroy();
	}
	if (EndPhase == EMissionPhase::Victory && CurrentMission <= 3) SaveFleet();
	Phase = EndPhase;
	PhaseTime = 0.f;
	CaptionTitle = Title;
	CaptionBody = Body;
	if (EndPhase == EMissionPhase::Victory && CurrentMission <= 3)
	{
		CaptionBody = FString::Printf(TEXT("%d allied ships ready for Mission %d"), Checkpoints.FindChecked(CurrentMission + 1).Num(), CurrentMission + 1);
	}
	ObjectiveText = EndPhase == EMissionPhase::Victory ? TEXT("Mission Complete") : TEXT("Mission Failed");
	if (AFighterPawn* Player = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0)))
	{
		Player->SetCutsceneControl(true);
	}
	if (APlayerController* PC = GetWorld()->GetFirstPlayerController())
	{
		if (CutsceneCamera) PC->SetViewTargetWithBlend(CutsceneCamera, 0.8f);
	}
	if (EndPhase == EMissionPhase::Victory && !bSelfReviewMode)
	{
		if (USoundBase* Sfx = LoadObject<USoundBase>(nullptr, TEXT("/Game/Audio/SFX_Victory.SFX_Victory")))
		{
			UGameplayStatics::PlaySound2D(GetWorld(), Sfx, 0.55f);
		}
	}
}

void AMissionOneDirector::UpdateEndOrbit(float Dt)
{
	PhaseTime += Dt;
	const FVector Focus = UGameplayStatics::GetPlayerPawn(GetWorld(), 0)
		? UGameplayStatics::GetPlayerPawn(GetWorld(), 0)->GetActorLocation()
		: BaseLocation;
	SetOverheadCamera(Focus, 24000.f);
}

void AMissionOneDirector::NotifyShipDestroyed(AAIShip* Ship)
{
	if (!Ship || Ship->bCutsceneShip) return;
	if (Ship->Faction == EShipFaction::Terran)
	{
		Kills++;
		Score += FMath::RoundToInt((Ship->MaxShield + Ship->MaxHull) * 2.5f);
		if (Ship->bIsTransport) TransportsDestroyed++;
	}
	else if (Ship->bIsTransport)
	{
		SuppliesLost++;
	}
}

void AMissionOneDirector::NotifyShipEscaped(AAIShip* Ship)
{
	if (!Ship || Ship->bCutsceneShip) return;
	JumpedHulls.Add(Ship->ShipKey);
	EscapedAllies++;
	Score += 500;
}

void AMissionOneDirector::NotifyEnemyTransportEscaped(AAIShip* Ship)
{
	if (!Ship || Ship->bCutsceneShip) return;
	TransportsEscaped++;
}

void AMissionOneDirector::NotifySupplyDelivered(AAIShip* Ship)
{
	if (!Ship || Ship->bCutsceneShip) return;
	SuppliesDelivered++;
	Score += 750;
}

void AMissionOneDirector::NotifyPlayerDestroyed()
{
	if (Phase == EMissionPhase::Victory || Phase == EMissionPhase::Defeat) return;
	EnterEndPhase(EMissionPhase::Defeat, TEXT("OBJECTIVES FAILED"),
	              TEXT("Your ship, the KFS Vengeance, has been destroyed! Press R to Retry."));
}

int32 AMissionOneDirector::GetAliveAlliesCount() const
{
	int32 Count = 0;
	for (const auto& Ptr : AlliedShips)
	{
		if (const AAIShip* S = Ptr.Get())
		{
			if (!S->bDestroyed && !S->bEscaped) Count++;
		}
	}
	return Count;
}

int32 AMissionOneDirector::GetAliveHostilesCount() const
{
	int32 Count = 0;
	for (const auto& Ptr : HostileShips)
	{
		if (const AAIShip* S = Ptr.Get())
		{
			if (!S->bDestroyed && !S->bEscaped) Count++;
		}
	}
	return Count;
}

int32 AMissionOneDirector::GetAliveEnemyTransportsCount() const
{
	int32 Count = 0;
	for (const auto& Ptr : HostileShips)
	{
		if (const AAIShip* S = Ptr.Get())
		{
			if (!S->bDestroyed && !S->bEscaped && S->bIsTransport) Count++;
		}
	}
	return Count;
}

AAIShip* AMissionOneDirector::GetBossOutpost() const
{
	for (const auto& Ptr : ObjectiveStations)
	{
		if (AAIShip* S = Ptr.Get())
		{
			if (!S->bDestroyed) return S;
		}
	}
	return BossOutpost.Get();
}

void AMissionOneDirector::GetObjectiveStationSummary(int32& OutAlive, int32& OutTotal, float& OutHealthPct, FString& OutLabel) const
{
	OutAlive = 0;
	OutTotal = ObjectiveStations.Num();
	OutLabel = StationGroupLabel;
	float CurHP = 0.f;
	float MaxHP = 0.f;
	for (const auto& Ptr : ObjectiveStations)
	{
		if (const AAIShip* S = Ptr.Get())
		{
			MaxHP += (S->MaxShield + S->MaxHull);
			if (!S->bDestroyed)
			{
				OutAlive++;
				CurHP += (S->CurrentShield + S->CurrentHull);
			}
		}
	}
	OutHealthPct = MaxHP > 0.f ? FMath::Clamp(CurHP / MaxHP, 0.f, 1.f) : 0.f;
}

void AMissionOneDirector::RecordReviewShotTelemetry(const FString& Filename, const FString& CameraLabel)
{
	int32 ProjCount = 0;
	for (TActorIterator<AFighterProjectile> It(GetWorld()); It; ++It)
	{
		ProjCount++;
		ReviewMaxZDriftCm = FMath::Max(ReviewMaxZDriftCm, FMath::Abs(static_cast<float>(It->GetActorLocation().Z)));
	}
	for (TActorIterator<AAIShip> It(GetWorld()); It; ++It)
	{
		if (!It->bDestroyed && !It->bEscaped)
		{
			ReviewMaxZDriftCm = FMath::Max(ReviewMaxZDriftCm, FMath::Abs(static_cast<float>(It->GetActorLocation().Z)));
		}
	}

	float PlayerPxSize = 0.f;
	if (AFighterPawn* Player = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0)))
	{
		ReviewMaxZDriftCm = FMath::Max(ReviewMaxZDriftCm, FMath::Abs(static_cast<float>(Player->GetActorLocation().Z)));
		if (APlayerController* PC = GetWorld()->GetFirstPlayerController())
		{
			const FVector Center = Player->GetActorLocation();
			const FVector Right = Player->GetActorRightVector();
			const float HalfW = 800.f;
			FVector2D P0, P1;
			if (PC->ProjectWorldLocationToScreen(Center - Right * HalfW, P0, false) &&
			    PC->ProjectWorldLocationToScreen(Center + Right * HalfW, P1, false))
			{
				PlayerPxSize = FVector2D::Distance(P0, P1);
			}
		}
	}

	const FString Entry = FString::Printf(
		TEXT("{\"file\":\"%s\",\"camera\":\"%s\",\"mission\":%d,\"alive_allies\":%d,\"alive_hostiles\":%d,\"projectiles\":%d,\"player_px_size\":%.2f}"),
		*Filename, *CameraLabel, CurrentMission, GetAliveAlliesCount(), GetAliveHostilesCount(), ProjCount, PlayerPxSize);
	ReviewShotJsonEntries.Add(Entry);
}

void AMissionOneDirector::WriteReviewTelemetry()
{
	const float AvgFrameMs = ReviewFrameCount > 0 ? (ReviewTimeSum / ReviewFrameCount) * 1000.f : 0.f;
	const float AvgFps = AvgFrameMs > 0.01f ? 1000.f / AvgFrameMs : 0.f;
	int32 VPW = 0, VPH = 0;
	if (APlayerController* PC = GetWorld()->GetFirstPlayerController())
	{
		PC->GetViewportSize(VPW, VPH);
	}

	const TArray<FString> MatNames = {
		TEXT("M_SpaceBackdrop"),
		TEXT("M_SiriusPrime"),
		TEXT("M_SaturnRings"),
		TEXT("M_Moon"),
		TEXT("M_StarPoint"),
		TEXT("M_PlanetAtmosphere"),
		TEXT("M_PlasmaBolt"),
		TEXT("M_EnginePlume"),
		TEXT("M_WarpPortal"),
		TEXT("M_ExplosionCore"),
		TEXT("M_ShieldHit"),
	};
	TArray<FString> MatEntries;
	for (const FString& Name : MatNames)
	{
		const FString Path = FString::Printf(TEXT("/Game/Materials/%s.%s"), *Name, *Name);
		const bool bLoaded = LoadObject<UMaterialInterface>(nullptr, *Path) != nullptr;
		MatEntries.Add(FString::Printf(TEXT("\"%s\":%s"), *Name, bLoaded ? TEXT("true") : TEXT("false")));
	}

	const FString Json = FString::Printf(
		TEXT("{\n  \"avg_fps\": %.2f,\n  \"avg_frame_ms\": %.2f,\n  \"viewport_w\": %d,\n  \"viewport_h\": %d,\n  \"max_z_drift_cm\": %.3f,\n  \"cutscene_phase_bug_check\": %s,\n  \"materials_loaded\": {%s},\n  \"shots\": [\n    %s\n  ]\n}\n"),
		AvgFps, AvgFrameMs, VPW, VPH, ReviewMaxZDriftCm,
		bCutscenePhaseBugDetected ? TEXT("true") : TEXT("false"),
		*FString::Join(MatEntries, TEXT(", ")),
		*FString::Join(ReviewShotJsonEntries, TEXT(",\n    ")));

	const FString OutPath = ReviewOutDir / TEXT("telemetry.json");
	FFileHelper::SaveStringToFile(Json, *OutPath, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
	UE_LOG(LogTemp, Display, TEXT("SelfReview wrote telemetry to %s"), *OutPath);
}

void AMissionOneDirector::UpdateSelfReview(float Dt)
{
	if (ReviewSuite == TEXT("campaign"))
	{
		UpdateSelfReviewCampaign(Dt);
		return;
	}

	ReviewTimeSum += Dt;
	ReviewFrameCount++;

	static const TCHAR* ShotNames[7] = {
		TEXT("01_m1_cutscene_sirius.png"),
		TEXT("02_m1_cutscene_clash.png"),
		TEXT("03_m1_combat_tactical.png"),
		TEXT("04_m1_combat_chase.png"),
		TEXT("05_m2_gathering.png"),
		TEXT("06_m3_systems_edge.png"),
		TEXT("07_hero_closeup.png"),
	};
	static const TCHAR* ShotCameras[7] = {
		TEXT("OverheadCutscene"),
		TEXT("OverheadCutscene"),
		TEXT("Tactical25D"),
		TEXT("ActionChase"),
		TEXT("Tactical25D"),
		TEXT("Tactical25D"),
		TEXT("HeroCloseup"),
	};

	if (ReviewStep >= 7)
	{
		WriteReviewTelemetry();
		bSelfReviewMode = false;
		FPlatformMisc::RequestExit(false);
		return;
	}

	if (ReviewStage == 0)
	{
		AFighterPawn* Player = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0));
		APlayerController* PC = GetWorld()->GetFirstPlayerController();

		if (ReviewStep == 0)
		{
			StartMission(1);
			PhaseTime = 1.8f;
			UpdateM1Intro(0.f);
			ReviewFramesLeft = 24;
		}
		else if (ReviewStep == 1)
		{
			StartMission(1);
			SetupMissionCombat(1, false);
			bCutscenePhaseBugDetected = !Player || Phase != EMissionPhase::IntroCutscene || !Player->IsInCutscene();
			StartMission(1);
			PhaseTime = 16.f;
			UpdateM1Intro(0.f);
			ReviewFramesLeft = 110;
		}
		else if (ReviewStep == 2)
		{
			StartMission(1);
			SkipIntro();
			if (Player)
			{
				Player->SetCameraStyle(ECameraStyle::Tactical25D);
				Player->ResetFlightState(FTransform(FRotator(0.f, 10.f, 0.f), BaseLocation + FVector(16500.f, 0.f, 0.f)));
				Player->SetCutsceneControl(false);
				Player->HullMesh->SetVisibility(true, true);
				if (PC) PC->SetViewTargetWithBlend(Player, 0.f);
			}
			const FVector PPos = Player ? Player->GetActorLocation() : BaseLocation + FVector(16500.f, 0.f, 0.f);
			int32 Idx = 0;
			for (const auto& Ptr : HostileShips)
			{
				if (AAIShip* H = Ptr.Get())
				{
					if (Idx == 0) H->SetActorLocationAndRotation(PPos + FVector(8800.f, -1200.f, 0.f), FRotator(0.f, 175.f, 0.f));
					else if (Idx == 1) H->SetActorLocationAndRotation(PPos + FVector(10200.f, 1800.f, 0.f), FRotator(0.f, 185.f, 0.f));
					else if (Idx == 2) H->SetActorLocationAndRotation(PPos + FVector(11800.f, -3400.f, 0.f), FRotator(0.f, 165.f, 0.f));
					else if (Idx == 3) H->SetActorLocationAndRotation(PPos + FVector(12600.f, 3800.f, 0.f), FRotator(0.f, 195.f, 0.f));
					Idx++;
				}
			}
			if (AAIShip* Kestrel = SpawnFleetShip(FName(TEXT("kestrel")), EShipFaction::Terran, PPos + FVector(9800.f, 400.f, 0.f), FRotator(0.f, 180.f, 0.f), false))
			{
				ASpaceEffectActor::SpawnShieldRipple(GetWorld(), Kestrel->GetActorLocation(), FLinearColor(0.28f, 0.92f, 1.0f), 2.2f);
			}
			ASpaceEffectActor::SpawnExplosion(GetWorld(), PPos + FVector(11200.f, -2600.f, 0.f), 2.4f);
			if (Player) { Player->LockNearestHostile(); Player->TriggerReviewSalvo(); }
			ReviewFramesLeft = 22;
		}
		else if (ReviewStep == 3)
		{
			if (Player)
			{
				Player->SetCameraStyle(ECameraStyle::ActionChase);
				Player->LockNearestHostile();
				Player->TriggerReviewSalvo();
				if (PC) PC->SetViewTargetWithBlend(Player, 0.f);
			}
			ReviewFramesLeft = 20;
		}
		else if (ReviewStep == 4)
		{
			StartMission(2);
			SkipIntro();
			const FVector Mid = FMath::Lerp(BaseLocation, JumpPointLocation, 0.56f);
			if (Player)
			{
				Player->SetCameraStyle(ECameraStyle::Tactical25D);
				Player->ResetFlightState(FTransform(FRotator(0.f, 24.f, 0.f), Mid + FVector(-4500.f, -1500.f, 0.f)));
				Player->SetCutsceneControl(false);
				Player->HullMesh->SetVisibility(true, true);
				if (PC) PC->SetViewTargetWithBlend(Player, 0.f);
			}
			int32 AIdx = 0;
			for (const auto& Ptr : AlliedShips)
			{
				if (AAIShip* A = Ptr.Get())
				{
					A->Behavior = EAIBehavior::EscortToJump;
					A->SetActorLocationAndRotation(Mid + FVector(-2000.f + AIdx * 1800.f, (AIdx % 2 == 0 ? -2400.f : 2400.f), 0.f), FRotator(0.f, 24.f, 0.f));
					AIdx++;
				}
			}
			int32 HIdx = 0;
			for (const auto& Ptr : HostileShips)
			{
				if (AAIShip* H = Ptr.Get())
				{
					if (HIdx < 3)
					{
						H->SetActorLocationAndRotation(Mid + FVector(6500.f + HIdx * 1500.f, -6000.f + HIdx * 4200.f, 0.f), FRotator(0.f, 200.f, 0.f));
					}
					HIdx++;
				}
			}
			if (Player) { Player->LockNearestHostile(); Player->TriggerReviewSalvo(); }
			ReviewFramesLeft = 22;
		}
		else if (ReviewStep == 5)
		{
			StartMission(3);
			SkipIntro();
			const FVector OutpostPos = BossOutpost.IsValid() ? BossOutpost->GetActorLocation() : FVector(26000.f, 12000.f, 0.f);
			if (Player)
			{
				Player->SetCameraStyle(ECameraStyle::Tactical25D);
				Player->ResetFlightState(FTransform(FRotator(0.f, 15.f, 0.f), OutpostPos + FVector(-11000.f, -2500.f, 0.f)));
				Player->SetCutsceneControl(false);
				Player->HullMesh->SetVisibility(true, true);
				if (PC) PC->SetViewTargetWithBlend(Player, 0.f);
			}
			int32 AIdx = 0;
			for (const auto& Ptr : AlliedShips)
			{
				if (AAIShip* A = Ptr.Get())
				{
					A->SetActorLocationAndRotation(OutpostPos + FVector(-16300.f + AIdx * 1100.f, -13000.f + AIdx * 6900.f, 0.f), FRotator(0.f, 15.f, 0.f));
					AIdx++;
				}
			}
			ASpaceEffectActor::SpawnExplosion(GetWorld(), OutpostPos + FVector(-3500.f, 2200.f, 0.f), 2.9f);
			if (Player) { Player->LockNearestHostile(); Player->TriggerReviewSalvo(); }
			ReviewFramesLeft = 22;
		}
		else if (ReviewStep == 6)
		{
			ClearAllShips();
			const FVector HeroPos(0.f, 0.f, 0.f);
			if (Player)
			{
				Player->ApplyShipByKey(FName(TEXT("vesper")));
				Player->ResetFlightState(FTransform(FRotator(0.f, 18.f, 0.f), HeroPos));
				Player->SetCutsceneControl(true);
				Player->HullMesh->SetVisibility(true, true);
			}
			SpawnFleetShip(FName(TEXT("nautilus")), EShipFaction::Katuri, FVector(-3600.f, 3800.f, 0.f), FRotator(0.f, 14.f, 0.f), true);
			SpawnFleetShip(FName(TEXT("dart")), EShipFaction::Terran, FVector(5200.f, 1600.f, 0.f), FRotator(0.f, -165.f, 0.f), true);
			ASpaceEffectActor::SpawnWarpFlash(GetWorld(), FVector(9500.f, 6500.f, 0.f), FLinearColor(0.24f, 0.94f, 1.0f), 1.2f);
			if (Player) Player->TriggerReviewSalvo();

			if (CutsceneCamera)
			{
				const FVector CamPos(2300.f, -2400.f, 1250.f);
				CutsceneCamera->SetActorLocation(CamPos);
				CutsceneCamera->SetActorRotation((FVector(0.f, 150.f, 0.f) - CamPos).Rotation());
				if (PC) PC->SetViewTargetWithBlend(CutsceneCamera, 0.f);
			}
			ReviewFramesLeft = 20;
		}
		ReviewStage = 1;
		return;
	}

	if (ReviewStage == 1)
	{
		if (ReviewStep == 2 || ReviewStep == 3 || ReviewStep == 4 || ReviewStep == 5)
		{
			UpdateCombat(Dt);
		}
		ReviewFramesLeft--;
		if (ReviewFramesLeft <= 0)
		{
			const FString Filename = ShotNames[ReviewStep];
			const FString FullPath = ReviewOutDir / Filename;
			RecordReviewShotTelemetry(Filename, ShotCameras[ReviewStep]);
			FScreenshotRequest::RequestScreenshot(FullPath, true, false);
			ReviewStage = 2;
			ReviewFramesLeft = 10;
		}
		return;
	}

	if (ReviewStage == 2)
	{
		ReviewFramesLeft--;
		if (ReviewFramesLeft <= 0)
		{
			ReviewStep++;
			ReviewStage = 0;
		}
	}
}

void AMissionOneDirector::UpdateSelfReviewCampaign(float Dt)
{
	ReviewTimeSum += Dt;
	ReviewFrameCount++;

	static const TCHAR* ShotNames[8] = {
		TEXT("01_m4_transport_alley.png"),
		TEXT("02_m5_siege_lines.png"),
		TEXT("03_m6_desperate_times.png"),
		TEXT("04_m7_starbase_69.png"),
		TEXT("05_m8_carrier_battle.png"),
		TEXT("06_m9_god_of_war.png"),
		TEXT("07_m10_apocalypse_now.png"),
		TEXT("08_starbases_closeup.png"),
	};
	static const TCHAR* ShotCameras[8] = {
		TEXT("Tactical25D"),
		TEXT("Tactical25D"),
		TEXT("Tactical25D"),
		TEXT("Tactical25D"),
		TEXT("Tactical25D"),
		TEXT("Tactical25D"),
		TEXT("Tactical25D"),
		TEXT("HeroCloseup"),
	};

	if (ReviewStep >= 8)
	{
		WriteReviewTelemetry();
		bSelfReviewMode = false;
		FPlatformMisc::RequestExit(false);
		return;
	}

	if (ReviewStage == 0)
	{
		AFighterPawn* Player = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0));
		APlayerController* PC = GetWorld()->GetFirstPlayerController();

		if (ReviewStep == 0) // M4 Transport Alley (Jump Point visible upper-right)
		{
			StartMission(4);
			SkipIntro();
			if (Player)
			{
				Player->SetCameraStyle(ECameraStyle::Tactical25D);
				Player->ResetFlightState(FTransform(FRotator(0.f, 22.f, 0.f), JumpPointLocation + FVector(-19000.f, -7000.f, 0.f)));
				Player->SetCutsceneControl(false);
				Player->HullMesh->SetVisibility(true, true);
				if (PC) PC->SetViewTargetWithBlend(Player, 0.f);
			}
			int32 HIdx = 0;
			int32 EIdx = 0;
			for (const auto& Ptr : HostileShips)
			{
				if (AAIShip* H = Ptr.Get())
				{
					if (H->bIsTransport)
					{
						H->SetActorLocationAndRotation(JumpPointLocation + FVector(-11000.f + HIdx * 2500.f, -6500.f + HIdx * 4200.f, 0.f), FRotator(0.f, 22.f, 0.f));
						HIdx++;
					}
					else
					{
						H->SetActorLocationAndRotation(JumpPointLocation + FVector(-5500.f + (EIdx % 2) * 2800.f, -10500.f + EIdx * 3600.f, 0.f), FRotator(0.f, 180.f, 0.f));
						EIdx++;
					}
				}
			}
			int32 AIdx = 0;
			for (const auto& Ptr : AlliedShips)
			{
				if (AAIShip* A = Ptr.Get())
				{
					A->SetActorLocationAndRotation(JumpPointLocation + FVector(-23000.f + AIdx * 1200.f, -13500.f + AIdx * 4200.f, 0.f), FRotator(0.f, 22.f, 0.f));
					AIdx++;
				}
			}
			ASpaceEffectActor::SpawnExplosion(GetWorld(), JumpPointLocation + FVector(-8500.f, -2000.f, 0.f), 2.4f);
			if (Player) { Player->LockNearestHostile(); Player->TriggerReviewSalvo(); }
			ReviewFramesLeft = 24;
		}
		else if (ReviewStep == 1) // M5 Siege Lines (Wave 3)
		{
			StartMission(5);
			SkipIntro();
			StartM5Wave(3, true);
			if (Player)
			{
				Player->SetCameraStyle(ECameraStyle::Tactical25D);
				Player->ResetFlightState(FTransform(FRotator(0.f, 0.f, 0.f), BaseLocation + FVector(6000.f, 0.f, 0.f)));
				Player->SetCutsceneControl(false);
				Player->HullMesh->SetVisibility(true, true);
				if (PC) PC->SetViewTargetWithBlend(Player, 0.f);
			}
			int32 HIdx = 0;
			for (const auto& Ptr : HostileShips)
			{
				if (AAIShip* H = Ptr.Get())
				{
					if (HIdx < 6)
					{
						H->SetActorLocationAndRotation(BaseLocation + FVector(16500.f + (HIdx % 3) * 2600.f, -6500.f + HIdx * 2600.f, 0.f), FRotator(0.f, 180.f, 0.f));
					}
					HIdx++;
				}
			}
			ASpaceEffectActor::SpawnExplosion(GetWorld(), BaseLocation + FVector(17200.f, -2000.f, 0.f), 2.8f);
			ASpaceEffectActor::SpawnShieldRipple(GetWorld(), BaseLocation + FVector(18500.f, 2200.f, 0.f), FLinearColor(1.0f, 0.56f, 0.22f), 2.6f);
			if (Player) { Player->LockNearestHostile(); Player->TriggerReviewSalvo(); }
			ReviewFramesLeft = 24;
		}
		else if (ReviewStep == 2) // M6 Desperate Times (Tarymar + 2 Citadels flanking cleanly)
		{
			StartMission(6);
			SkipIntro();
			StartM6Wave(3, true);
			if (Player)
			{
				Player->SetCameraStyle(ECameraStyle::Tactical25D);
				Player->ResetFlightState(FTransform(FRotator(0.f, 180.f, 0.f), BaseLocation + FVector(-2000.f, 0.f, 0.f)));
				Player->SetCutsceneControl(false);
				Player->HullMesh->SetVisibility(true, true);
				if (PC) PC->SetViewTargetWithBlend(Player, 0.f);
			}
			int32 HIdx = 0;
			for (const auto& Ptr : HostileShips)
			{
				if (AAIShip* H = Ptr.Get())
				{
					if (HIdx < 6)
					{
						H->SetActorLocationAndRotation(BaseLocation + FVector(-16500.f - (HIdx % 2) * 3200.f, -9000.f + HIdx * 3600.f, 0.f), FRotator::ZeroRotator);
					}
					HIdx++;
				}
			}
			ASpaceEffectActor::SpawnExplosion(GetWorld(), BaseLocation + FVector(-17500.f, -1500.f, 0.f), 3.0f);
			if (Player) { Player->LockNearestHostile(); Player->TriggerReviewSalvo(); }
			ReviewFramesLeft = 24;
		}
		else if (ReviewStep == 3) // M7 Starbase 69 (Centauri + full Starbase 69 + Nymphs on docking apron)
		{
			StartMission(7);
			SkipIntro();
			if (Player)
			{
				Player->SetCameraStyle(ECameraStyle::Tactical25D);
				Player->ResetFlightState(FTransform(FRotator(0.f, 0.f, 0.f), JumpPointLocation + FVector(-14000.f, -1500.f, 0.f)));
				Player->SetCutsceneControl(false);
				Player->HullMesh->SetVisibility(true, true);
				if (PC) PC->SetViewTargetWithBlend(Player, 0.f);
			}
			int32 TIdx = 0;
			for (const auto& Ptr : AlliedShips)
			{
				if (AAIShip* A = Ptr.Get())
				{
					if (A->bIsTransport)
					{
						A->SetActorLocationAndRotation(JumpPointLocation + FVector(-10500.f, -4800.f + TIdx * 9600.f, 0.f), FRotator::ZeroRotator);
						TIdx++;
					}
				}
			}
			int32 HIdx = 0;
			for (const auto& Ptr : HostileShips)
			{
				if (AAIShip* H = Ptr.Get())
				{
					if (HIdx < 5)
					{
						const float Side = (HIdx % 2 == 0) ? -11500.f : 11500.f;
						H->SetActorLocationAndRotation(JumpPointLocation + FVector(-6000.f + (HIdx / 2) * 4500.f, Side, 0.f), FRotator(0.f, 200.f, 0.f));
					}
					HIdx++;
				}
			}
			ASpaceEffectActor::SpawnShieldRipple(GetWorld(), JumpPointLocation, FLinearColor(0.24f, 0.94f, 1.0f), 6.2f);
			if (Player) { Player->LockNearestHostile(); Player->TriggerReviewSalvo(); }
			ReviewFramesLeft = 24;
		}
		else if (ReviewStep == 4) // M8 Carrier Battle (Saturn + silky golden rings + separated fleets)
		{
			StartMission(8);
			SkipIntro();
			if (Player)
			{
				Player->SetCameraStyle(ECameraStyle::Tactical25D);
				Player->ResetFlightState(FTransform(FRotator(0.f, 0.f, 0.f), FVector(0.f, 0.f, 0.f)));
				Player->SetCutsceneControl(false);
				Player->HullMesh->SetVisibility(true, true);
				if (PC) PC->SetViewTargetWithBlend(Player, 0.f);
			}
			const TArray<FVector> AllyGrid = {
				FVector(-15000.f, -11000.f, 0.f), FVector(-15000.f, 11000.f, 0.f),
				FVector( -9500.f,  -6500.f, 0.f), FVector( -9500.f,  6500.f, 0.f),
				FVector( -7000.f, -12000.f, 0.f), FVector( -7000.f,  -2000.f, 0.f),
				FVector( -7000.f,   2500.f, 0.f), FVector( -7000.f,  12000.f, 0.f),
			};
			int32 AIdx = 0;
			for (const auto& Ptr : AlliedShips)
			{
				if (AAIShip* A = Ptr.Get())
				{
					A->SetActorLocationAndRotation(AllyGrid[AIdx % AllyGrid.Num()], FRotator::ZeroRotator);
					AIdx++;
				}
			}
			const TArray<FVector> HostileGrid = {
				FVector(18000.f,      0.f, 0.f), FVector(15000.f, -9500.f, 0.f),
				FVector(15000.f,   9500.f, 0.f), FVector(12000.f, -4800.f, 0.f),
				FVector(12000.f,   4800.f, 0.f), FVector(11000.f, -10000.f, 0.f),
				FVector(11000.f,  10000.f, 0.f),
			};
			int32 HIdx = 0;
			for (const auto& Ptr : HostileShips)
			{
				if (AAIShip* H = Ptr.Get())
				{
					H->SetActorLocationAndRotation(HostileGrid[HIdx % HostileGrid.Num()], FRotator(0.f, 180.f, 0.f));
					HIdx++;
				}
			}
			ASpaceEffectActor::SpawnExplosion(GetWorld(), FVector(11500.f, 1500.f, 0.f), 3.4f);
			if (Player) { Player->LockNearestHostile(); Player->TriggerReviewSalvo(); }
			ReviewFramesLeft = 24;
		}
		else if (ReviewStep == 5) // M9 God of War (Mars + cleanly separated Outposts & fleet)
		{
			StartMission(9);
			SkipIntro();
			if (Player)
			{
				Player->SetCameraStyle(ECameraStyle::Tactical25D);
				Player->ResetFlightState(FTransform(FRotator(0.f, 20.f, 0.f), FVector(8000.f, 12000.f, 0.f)));
				Player->SetCutsceneControl(false);
				Player->HullMesh->SetVisibility(true, true);
				if (PC) PC->SetViewTargetWithBlend(Player, 0.f);
			}
			const TArray<FVector> AllyPos = {
				FVector(-4000.f,  4000.f, 0.f), FVector(-2000.f, 12500.f, 0.f),
				FVector( 2000.f,  6000.f, 0.f), FVector( 4000.f, 15000.f, 0.f),
				FVector( 2500.f,   500.f, 0.f), FVector( 4000.f,  9500.f, 0.f),
			};
			int32 AIdx = 0;
			for (const auto& Ptr : AlliedShips)
			{
				if (AAIShip* A = Ptr.Get())
				{
					A->SetActorLocationAndRotation(AllyPos[AIdx % AllyPos.Num()], FRotator(0.f, 20.f, 0.f));
					AIdx++;
				}
			}
			ASpaceEffectActor::SpawnExplosion(GetWorld(), FVector(19000.f, 9500.f, 0.f), 3.2f);
			if (Player) { Player->LockNearestHostile(); Player->TriggerReviewSalvo(); }
			ReviewFramesLeft = 24;
		}
		else if (ReviewStep == 6) // M10 Apocalypse Now (Earth + Moon + Fortress framed cleanly)
		{
			StartMission(10);
			SkipIntro();
			if (Player)
			{
				Player->SetCameraStyle(ECameraStyle::Tactical25D);
				Player->ResetFlightState(FTransform(FRotator(0.f, -15.f, 0.f), FVector(5000.f, -4000.f, 0.f)));
				Player->SetCutsceneControl(false);
				Player->HullMesh->SetVisibility(true, true);
				if (PC) PC->SetViewTargetWithBlend(Player, 0.f);
			}
			const TArray<FVector> ArmadaPos = {
				FVector(-10000.f,  7000.f, 0.f), FVector(-8500.f, -6500.f, 0.f),
				FVector( -4500.f,  2500.f, 0.f), FVector(-4000.f, -9500.f, 0.f),
				FVector(   500.f,  7500.f, 0.f), FVector(  500.f, -1500.f, 0.f),
				FVector(  1000.f, -8500.f, 0.f), FVector(-1500.f,  6000.f, 0.f),
			};
			int32 AIdx = 0;
			for (const auto& Ptr : AlliedShips)
			{
				if (AAIShip* A = Ptr.Get())
				{
					A->SetActorLocationAndRotation(ArmadaPos[AIdx % ArmadaPos.Num()], FRotator(0.f, -15.f, 0.f));
					AIdx++;
				}
			}
			ASpaceEffectActor::SpawnExplosion(GetWorld(), FVector(21000.f, -6000.f, 0.f), 3.8f);
			if (Player) { Player->LockNearestHostile(); Player->TriggerReviewSalvo(); }
			ReviewFramesLeft = 24;
		}
		else if (ReviewStep == 7) // Full-frame close-up of BOTH colossal starbases + KFS Vengeance
		{
			StartMission(10);
			ClearAllShips();
			CaptionTitle = TEXT("COLOSSAL STARBASES  —  STARBASE 69 & EARTH FORTRESS");
			CaptionBody = TEXT("Katuri Starbase 69 (195 m)   ·   KFS Vengeance   ·   Terran Earth Starbase (210 m)");
			if (AAIShip* SB = SpawnFleetShip(FName(TEXT("starbase")), EShipFaction::Katuri, FVector(-14500.f, -3000.f, 0.f), FRotator(0.f, 15.f, 0.f), true, false, TEXT("Starbase 69")))
			{
				SB->Behavior = EAIBehavior::StationaryOutpost;
			}
			if (AAIShip* Fort = SpawnFleetShip(FName(TEXT("fortress")), EShipFaction::Terran, FVector(14500.f, 3000.f, 0.f), FRotator(0.f, 195.f, 0.f), true, false, TEXT("Earth Starbase")))
			{
				Fort->Behavior = EAIBehavior::StationaryOutpost;
			}
			if (Player)
			{
				Player->ApplyShipByKey(FName(TEXT("vesper")));
				Player->ResetFlightState(FTransform(FRotator(0.f, 22.f, 0.f), FVector(0.f, -2500.f, 0.f)));
				Player->SetCutsceneControl(true);
				Player->HullMesh->SetVisibility(true, true);
			}
			if (CutsceneCamera)
			{
				const FVector CamPos(-1000.f, -37000.f, 22000.f);
				CutsceneCamera->SetActorLocation(CamPos);
				CutsceneCamera->SetActorRotation((FVector(0.f, 0.f, 0.f) - CamPos).Rotation());
				if (PC) PC->SetViewTargetWithBlend(CutsceneCamera, 0.f);
			}
			ReviewFramesLeft = 24;
		}
		ReviewStage = 1;
		return;
	}

	if (ReviewStage == 1)
	{
		if (ReviewStep < 7 && ReviewFramesLeft == 8)
		{
			if (AFighterPawn* Player = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0)))
			{
				Player->LockNearestHostile();
				Player->TriggerReviewSalvo();
			}
		}
		ReviewFramesLeft--;
		if (ReviewFramesLeft <= 0)
		{
			const FString Filename = ShotNames[ReviewStep];
			const FString FullPath = ReviewOutDir / Filename;
			RecordReviewShotTelemetry(Filename, ShotCameras[ReviewStep]);
			FScreenshotRequest::RequestScreenshot(FullPath, true, false);
			ReviewStage = 2;
			ReviewFramesLeft = 10;
		}
		return;
	}

	if (ReviewStage == 2)
	{
		ReviewFramesLeft--;
		if (ReviewFramesLeft <= 0)
		{
			ReviewStep++;
			ReviewStage = 0;
		}
	}
}

void AMissionOneDirector::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	const float Dt = FMath::Min(DeltaTime, 0.05f);

	if (bSelfReviewMode)
	{
#if WITH_EDITOR
		if (ReviewSuite == TEXT("flight"))
		{
			CheckFlight(Dt);
			return;
		}
#endif
		UpdateSelfReview(Dt);
		return;
	}

	if (APlayerController* PC = GetWorld()->GetFirstPlayerController())
	{
		if (PC->WasInputKeyJustPressed(EKeys::One))   { StartMission(1); return; }
		if (PC->WasInputKeyJustPressed(EKeys::Two))   { StartMission(2); return; }
		if (PC->WasInputKeyJustPressed(EKeys::Three)) { StartMission(3); return; }
		if (PC->WasInputKeyJustPressed(EKeys::Four))  { StartMission(4); return; }
		if (PC->WasInputKeyJustPressed(EKeys::Five))  { StartMission(5); return; }
		if (PC->WasInputKeyJustPressed(EKeys::Six))   { StartMission(6); return; }
		if (PC->WasInputKeyJustPressed(EKeys::Seven)) { StartMission(7); return; }
		if (PC->WasInputKeyJustPressed(EKeys::Eight)) { StartMission(8); return; }
		if (PC->WasInputKeyJustPressed(EKeys::Nine))  { StartMission(9); return; }
		if (PC->WasInputKeyJustPressed(EKeys::Zero))  { StartMission(10); return; }
		if (PC->WasInputKeyJustPressed(EKeys::PageUp))   { StartMission(CurrentMission < 10 ? CurrentMission + 1 : 1); return; }
		if (PC->WasInputKeyJustPressed(EKeys::PageDown)) { StartMission(CurrentMission > 1 ? CurrentMission - 1 : 10); return; }

		if (Phase == EMissionPhase::IntroCutscene &&
			(PC->WasInputKeyJustPressed(EKeys::SpaceBar) || PC->WasInputKeyJustPressed(EKeys::Enter)))
		{
			SkipIntro();
			return;
		}
		if (Phase == EMissionPhase::Victory &&
			(PC->WasInputKeyJustPressed(EKeys::SpaceBar) || PC->WasInputKeyJustPressed(EKeys::Enter)))
		{
			if (CurrentMission < 10) StartMission(CurrentMission + 1);
			else StartMission(1);
			return;
		}
		if ((Phase == EMissionPhase::Victory || Phase == EMissionPhase::Defeat) &&
			PC->WasInputKeyJustPressed(EKeys::R))
		{
			RestartMission();
			return;
		}
	}

	switch (Phase)
	{
	case EMissionPhase::IntroCutscene:
		switch (CurrentMission)
		{
		case 1:  UpdateM1Intro(Dt); break;
		case 2:  UpdateM2Intro(Dt); break;
		case 3:  UpdateM3Intro(Dt); break;
		case 4:  UpdateM4Intro(Dt); break;
		case 5:  UpdateM5Intro(Dt); break;
		case 6:  UpdateM6Intro(Dt); break;
		case 7:  UpdateM7Intro(Dt); break;
		case 8:  UpdateM8Intro(Dt); break;
		case 9:  UpdateM9Intro(Dt); break;
		default: UpdateM10Intro(Dt); break;
		}
		break;
	case EMissionPhase::CombatWave1:
	case EMissionPhase::CombatWave2:
	case EMissionPhase::CombatWave3:
		UpdateCombat(Dt);
		break;
	case EMissionPhase::Victory:
		if (bFinaleActive) UpdateM10Finale(Dt);
		else UpdateEndOrbit(Dt);
		break;
	case EMissionPhase::Defeat:
		UpdateEndOrbit(Dt);
		break;
	}
}

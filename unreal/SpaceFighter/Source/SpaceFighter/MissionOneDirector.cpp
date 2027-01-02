#include "MissionOneDirector.h"
#include "SafeSave.h"
#include "GameConfig.h"
#include "GameMenu.h"
#include "Gamepad.h"
#include "Hazards.h"
#include "SolidRocks.h"
#include "MissionMenu.h"
#include "PilotHulls.h"
#include "PilotRefits.h"
#include "FlightCombat.h"

#include "AIShip.h"
#include "AudioMixerBlueprintLibrary.h"
#include "BattleAudio.h"
#include "CombatRegistry.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Engine/Engine.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "FighterPawn.h"
#include "Comms.h"
#include "FleetCheckpoint.h"
#include "FleetCommand.h"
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
#include "SpaceEffectActor.h"
#include "SpaceEnvironment.h"
#include "SpacePowerup.h"
#include "UnrealClient.h"

namespace
{
	// Mission 3 corners: outpost northwest, picket southeast, assault group just short of it.
	const FVector M3Outpost(50000.f, -50000.f, 0.f);
	const FVector M3Picket(-36000.f, 62000.f, 0.f);
	const FVector M3Assault(-48000.f, 14000.f, 0.f);
}

AMissionOneDirector::AMissionOneDirector()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bTickEvenWhenPaused = true;
}

FVector AMissionOneDirector::RS2SectorPos(float U, float V)
{
	// Maps RS2 normalized sector coordinates (U: left->right [0..1], V: top->bottom [0..1])
	// directly onto UE overhead screen orientation (+X up/north, +Y right/east).
	return FVector((0.5f - V) * 96000.f, (U - 0.5f) * 96000.f, 0.f);
}

void AMissionOneDirector::ResetTrickleSpawner()
{
	bTrickleActive = false;
	bTrickleFinished = false;
	bTrickleTransports = false;
	TrickleEdgeMask = 0;
	TrickleStageIndex = 0;
	TrickleStageElapsed = 0.f;
	TrickleNextSpawnTimer = 0.f;
	TrickleStages.Reset();
	ActiveTricklePool.Reset();
	PendingArrivals.Reset();
}

void AMissionOneDirector::ConfigureMissionDropTable(int32 MissionNumber)
{
	KillsSinceLastDrop = 0;
	MissionDropPool.Reset();
	switch (MissionNumber)
	{
	case 1:
		MissionDropChance = 0.25f;
		MissionDropPool = { { EPowerupType::ShieldBoost, 100 }, { EPowerupType::BeamWeapon, 120 } };
		break;
	case 2:
		MissionDropChance = 0.25f;
		MissionDropPool = { { EPowerupType::ShieldBoost, 110 }, { EPowerupType::BeamWeapon, 100 }, { EPowerupType::BoltWeapon, 100 } };
		break;
	case 3:
		MissionDropChance = 0.30f;
		MissionDropPool = { { EPowerupType::ShieldBoost, 80 }, { EPowerupType::BeamWeapon, 80 }, { EPowerupType::BoltWeapon, 100 }, { EPowerupType::DoubleFire, 110 } };
		break;
	case 4:
		MissionDropChance = 0.33f;
		MissionDropPool = { { EPowerupType::BeamWeapon, 100 }, { EPowerupType::BoltWeapon, 100 } };
		break;
	case 5:
		MissionDropChance = 0.25f;
		MissionDropPool = { { EPowerupType::ShieldBoost, 120 }, { EPowerupType::BeamWeapon, 60 }, { EPowerupType::BoltWeapon, 100 }, { EPowerupType::DoubleFire, 100 }, { EPowerupType::Rockets, 100 } };
		break;
	case 6:
		MissionDropChance = 0.25f;
		MissionDropPool = { { EPowerupType::ShieldBoost, 120 }, { EPowerupType::DoubleFire, 100 }, { EPowerupType::BeamWeapon, 80 }, { EPowerupType::BoltWeapon, 80 }, { EPowerupType::Rockets, 60 } };
		break;
	default:
		MissionDropChance = 0.28f;
		MissionDropPool = { { EPowerupType::ShieldBoost, 100 }, { EPowerupType::BeamWeapon, 80 }, { EPowerupType::BoltWeapon, 90 }, { EPowerupType::Rockets, 90 }, { EPowerupType::DoubleFire, 100 } };
		break;
	}
	MissionDropChance = FMath::Clamp(MissionDropChance * FSpaceGameConfig::Get().PowerupDropChanceMultiplier, 0.f, 1.f);
}

void AMissionOneDirector::TryDropPowerup(const AAIShip* DestroyedEnemy)
{
	const float Now = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.f;
	if (!DestroyedEnemy || !DestroyedEnemy->WasCreditedToPlayer(Now) || MissionDropPool.Num() == 0 || MissionDropChance <= 0.f)
	{
		return;
	}
	bool bShouldDrop = (FMath::FRand() < MissionDropChance);
	if (!bShouldDrop)
	{
		KillsSinceLastDrop++;
		const int32 PityThreshold = FMath::Max(1, FMath::RoundToInt((1.f / MissionDropChance) * 1.5f));
		if (KillsSinceLastDrop >= PityThreshold)
		{
			bShouldDrop = true;
		}
	}
	if (!bShouldDrop) return;

	KillsSinceLastDrop = 0;
	int32 TotalWeight = 0;
	for (const FDropWeight& Entry : MissionDropPool) TotalWeight += Entry.Weight;
	int32 Roll = FMath::RandRange(0, FMath::Max(0, TotalWeight - 1));
	EPowerupType Picked = MissionDropPool[0].Type;
	for (const FDropWeight& Entry : MissionDropPool)
	{
		if (Roll < Entry.Weight)
		{
			Picked = Entry.Type;
			break;
		}
		Roll -= Entry.Weight;
	}
	ASpacePowerup::SpawnPowerup(GetWorld(), DestroyedEnemy->GetActorLocation(), Picked, DestroyedEnemy->GetVelocityVector());
}

void AMissionOneDirector::BeginTrickleMission(uint8 EdgeMask, const TArray<FTrickleStage>& Stages, bool bTransportOnly)
{
	ResetTrickleSpawner();
	TrickleEdgeMask = EdgeMask;
	TrickleStages = Stages;
	bTrickleTransports = bTransportOnly;
	bTrickleActive = TrickleStages.Num() > 0;
	bTrickleFinished = !bTrickleActive;
	if (bTrickleActive)
	{
		EnterTrickleStage(0, false);
	}
}

void AMissionOneDirector::EnterTrickleStage(int32 StageIndex, bool bSetPhase)
{
	if (!TrickleStages.IsValidIndex(StageIndex))
	{
		bTrickleActive = false;
		bTrickleFinished = true;
		if (!bAlmostClearShown)
		{
			bAlmostClearShown = true;
			CaptionTitle = TEXT("ALMOST CLEAR!");
			CaptionBody = TEXT("No more jump signatures detected. Destroy all remaining enemies!");
		}
		return;
	}

	TrickleStageIndex = StageIndex;
	TrickleStageElapsed = 0.f;
	const FTrickleStage& Stage = TrickleStages[StageIndex];
	for (const FTricklePoolEntry& Entry : Stage.AddedShips)
	{
		ActiveTricklePool.Add(Entry);
	}
	TrickleNextSpawnTimer = FMath::FRandRange(Stage.MinIntervalSec * 0.55f, Stage.MaxIntervalSec * 0.75f);

	if (bSetPhase)
	{
		if (StageIndex == 0) Phase = EMissionPhase::CombatWave1;
		else if (StageIndex == 1) Phase = EMissionPhase::CombatWave2;
		else Phase = EMissionPhase::CombatWave3;
	}
	if (!Stage.BannerTitle.IsEmpty())
	{
		CaptionTitle = Stage.BannerTitle;
		CombatTitle = Stage.BannerTitle;
	}
	if (!Stage.BannerBody.IsEmpty())
	{
		CaptionBody = Stage.BannerBody;
		CombatBody = Stage.BannerBody;
	}
	if (!Stage.ObjectiveLabel.IsEmpty())
	{
		ObjectiveText = Stage.ObjectiveLabel;
	}
	// Separate escorts from the transport pool so only Atlas arrivals can escape.
	if (CurrentMission == 4 && StageIndex > 0)
	{
		const FVector Flank(-30000, StageIndex == 1 ? -24000 : 24000, 0);
		SpawnFleetShip(StageIndex == 1 ? TEXT("kestrel") : TEXT("corsair"), EShipFaction::Terran,
		               Flank, (JumpPointLocation-Flank).Rotation(), false);
	}
	if (bSetPhase && StageIndex > 0 && !bSelfReviewMode)
	{
		UBattleAudio::PlayLocal(GetWorld(), TEXT("WaveAlert"), 0.19f, 0.65f);
		UBattleAudio::Sting(GetWorld(), TEXT("StingWave"));
	}
}

FVector AMissionOneDirector::PickTrickleSpawnPoint(uint8 EdgeMask) const
{
	TArray<int32> Edges;
	for (int32 Bit = 0; Bit < 4; ++Bit)
	{
		if (EdgeMask & (1 << Bit)) Edges.Add(Bit);
	}
	if (Edges.Num() == 0) Edges.Add(0);

	const APawn* Pilot = UGameplayStatics::GetPlayerPawn(GetWorld(), 0);
	const FVector PilotLoc = Pilot ? Pilot->GetActorLocation() : BaseLocation;
	const FSpaceGameConfig& Cfg = FSpaceGameConfig::Get();
	const float LateScale = (CurrentMission >= 6) ? Cfg.LateMissionSpawnScale : 1.f;
	const float EdgeDist = (CurrentMission >= 6) ? (Cfg.LateMissionTrickleEdge * LateScale) : 46000.f;
	const float LatSpan = (CurrentMission >= 6) ? (44000.f * LateScale) : 36000.f;
	const float MinPilotDist = (CurrentMission >= 6) ? (Cfg.LateMissionTrickleMinPilotDist * LateScale) : 34000.f;
	const float FallbackDist = (CurrentMission >= 6) ? (56000.f * LateScale) : 42000.f;

	for (int32 Attempt = 0; Attempt < 6; ++Attempt)
	{
		const int32 Edge = Edges[FMath::RandRange(0, Edges.Num() - 1)];
		FVector Candidate = FVector::ZeroVector;
		// Bit 0: North (+X), Bit 1: South (-X), Bit 2: East (+Y), Bit 3: West (-Y)
		switch (Edge)
		{
		case 0: Candidate = FVector( EdgeDist, FMath::FRandRange(-LatSpan, LatSpan), 0.f); break;
		case 1: Candidate = FVector(-EdgeDist, FMath::FRandRange(-LatSpan, LatSpan), 0.f); break;
		case 2: Candidate = FVector(FMath::FRandRange(-LatSpan, LatSpan),  EdgeDist, 0.f); break;
		default: Candidate = FVector(FMath::FRandRange(-LatSpan, LatSpan), -EdgeDist, 0.f); break;
		}
		if (FVector::Dist2D(Candidate, PilotLoc) >= MinPilotDist || Attempt == 5)
		{
			if (FVector::Dist2D(Candidate, PilotLoc) < MinPilotDist)
			{
				const FVector Away = (Candidate - PilotLoc).GetSafeNormal2D();
				Candidate = PilotLoc + (Away.IsNearlyZero() ? FVector::ForwardVector : Away) * FallbackDist;
			}
			return Candidate;
		}
	}
	return FVector(EdgeDist, 0.f, 0.f);
}

FName AMissionOneDirector::RollTrickleShip() const
{
	if (ActiveTricklePool.Num() == 0) return FName(TEXT("dart"));
	int32 TotalWeight = 0;
	for (const FTricklePoolEntry& Entry : ActiveTricklePool) TotalWeight += Entry.Weight;
	int32 Roll = FMath::RandRange(0, FMath::Max(0, TotalWeight - 1));
	for (const FTricklePoolEntry& Entry : ActiveTricklePool)
	{
		if (Roll < Entry.Weight) return Entry.Key;
		Roll -= Entry.Weight;
	}
	return ActiveTricklePool.Last().Key;
}

void AMissionOneDirector::UpdateTrickleSpawner(float Dt)
{
	// Process staggered group arrivals queued at the same jump point (RS2 gameobjectivelist 307-336).
	for (int32 I = PendingArrivals.Num() - 1; I >= 0; --I)
	{
		PendingArrivals[I].Delay -= Dt;
		if (PendingArrivals[I].Delay <= 0.f)
		{
			const FQueuedArrival Item = PendingArrivals[I];
			PendingArrivals.RemoveAtSwap(I);
			const FString Callsign = Item.bTransport ? TEXT("Terran Transport") : TEXT("");
			if (AAIShip* Ship = SpawnFleetShip(Item.Key, EShipFaction::Terran, Item.Location, Item.Rotation, false, false, Callsign))
			{
				if (Item.bTransport)
				{
					Ship->Behavior = EAIBehavior::TransportRun;
					Ship->JumpPointLocation = JumpPointLocation;
					TransportsTotal++;
				}
			}
		}
	}

	if (!bTrickleActive || !TrickleStages.IsValidIndex(TrickleStageIndex)) return;

	const FTrickleStage& Stage = TrickleStages[TrickleStageIndex];
	TrickleStageElapsed += Dt;
	TrickleNextSpawnTimer -= Dt;

	if (TrickleNextSpawnTimer <= 0.f)
	{
		const int32 MaxLive = bTrickleTransports ? 10 : 13;
		if (GetAliveHostilesCount() + PendingArrivals.Num() < MaxLive)
		{
			const int32 GroupCount = Stage.MaxGroupSize > 1 ? FMath::RandRange(1, Stage.MaxGroupSize) : 1;
			const FName ShipKey = RollTrickleShip();
			const FVector JumpLoc = PickTrickleSpawnPoint(TrickleEdgeMask);
			const FVector AimTarget = bTrickleTransports ? JumpPointLocation : BaseLocation;
			const FRotator Facing(0.f, (AimTarget - JumpLoc).Rotation().Yaw, 0.f);
			for (int32 K = 0; K < GroupCount; ++K)
			{
				FQueuedArrival Arrival;
				Arrival.Key = ShipKey;
				Arrival.Location = JumpLoc + FVector(FMath::FRandRange(-900.f, 900.f), FMath::FRandRange(-900.f, 900.f), 0.f);
				Arrival.Rotation = Facing;
				Arrival.Delay = K * 0.65f; // RS2 staggered 20-tick group arrival
				Arrival.bTransport = bTrickleTransports;
				PendingArrivals.Add(Arrival);
			}
		}
		TrickleNextSpawnTimer = FMath::FRandRange(Stage.MinIntervalSec, Stage.MaxIntervalSec);
	}

	if (Stage.StageDurationSec > 0.f && TrickleStageElapsed >= Stage.StageDurationSec)
	{
		EnterTrickleStage(TrickleStageIndex + 1, true);
	}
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
		CutsceneCamera->GetCameraComponent()->SetConstraintAspectRatio(false); // Fill an ultrawide screen.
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
		ReviewAltitudeExcessCm = 0.f;
		ReviewShotJsonEntries.Empty();
		bCaptureFrames = FParse::Param(FCommandLine::Get(), TEXT("CaptureFrames"));
		CaptureFrameIndex = 0;
		if (GetWorld()->AllowAudioPlayback() && FParse::Param(FCommandLine::Get(), TEXT("CaptureMix")))
		{
			bRecordingMix = true;
			UAudioMixerBlueprintLibrary::StartRecordingOutput(this, 20.f);
		}
	}
	StartMission(1);
	if (!bSelfReviewMode)
	{
		bOpeningMenu = true;
		OpenMissionMenu();
	}
}

void AMissionOneDirector::SaveFleet()
{
	TArray<FName>& Roster = Checkpoints.FindOrAdd(CurrentMission + 1);
	Roster = JumpedHulls;
	for (const auto& Ptr : AlliedShips)
	{
		const AAIShip* Ship = Ptr.Get();
		if (Ship && !Ship->bDestroyed && !Ship->bEscaped && !Ship->IsStationary() && !Ship->bIsCarrierCraft)
		{
			Roster.Add(Ship->ShipKey);
		}
	}
	Roster.Append(Reserve);
	// The first refit is chosen until the pilot picks another.
	RefitOffer = PilotRefits::Offer(CurrentMission, GetRefits());
	Refits.Add(CurrentMission + 1, GetRefits());
	if (RefitOffer.Num()) ChooseRefit(0);
	else WriteCheckpoint(CurrentMission + 1);
}

void AMissionOneDirector::WriteCheckpoint(int32 Mission)
{
	if (bSelfReviewMode && ReviewSuite != TEXT("flight")) return;
	UFleetCheckpoint* Save = CastChecked<UFleetCheckpoint>(UGameplayStatics::CreateSaveGameObject(UFleetCheckpoint::StaticClass()));
	Save->Hulls = Checkpoints.FindRef(Mission);
	Save->Refits = Refits.FindRef(Mission);
	const FString Slot = FleetSlotPrefix + FString::FromInt(Mission);
	if (!SafeSave::Write(Save, Slot))
	{
		UE_LOG(LogTemp, Warning, TEXT("Could not write %s. Fleet retained for this session."), *Slot);
	}
}

void AMissionOneDirector::RestoreFleet()
{
	JumpedHulls.Reset();
	ReturningHulls.Reset();
	if (CurrentMission < 2) return;
	if ((!bSelfReviewMode || ReviewSuite == TEXT("flight")) && !Checkpoints.Contains(CurrentMission))
	{
		const FString Slot = FleetSlotPrefix + FString::FromInt(CurrentMission);
		if (SafeSave::Exists(Slot))
		{
			if (UFleetCheckpoint* Save = Cast<UFleetCheckpoint>(SafeSave::Read(Slot)))
			{
				Checkpoints.Add(CurrentMission, Save->Hulls);
				Refits.Add(CurrentMission, Save->Refits);
			}
		}
	}
	for (FName Key : Checkpoints.FindRef(CurrentMission))
	{
		const FShipSpec* Spec = FShipCatalog::Find(Key);
		if (Spec && Spec->MaxSpeed > 0.f) // Ships that defected with Voss count too.
		{
			ReturningHulls.Add(Key);
		}
	}
}

void AMissionOneDirector::DeployVeterans()
{
	const int32 PerRank = CurrentMission >= 11 ? 8 : 5;
	const float SideStep = CurrentMission >= 11 ? 5600.f : 7300.f;
	const float RankStep = CurrentMission >= 11 ? 4800.f : 7600.f;
	const float Rear = CurrentMission >= 11 ? -10500.f : (CurrentMission >= 7 ? -15500.f : -7200.f);
	// Missions 13-18 open with a small first line and call the others in as the battle turns.
	const int32 Line = CurrentMission >= 13 ? FMath::Min(8, ReturningHulls.Num()) : ReturningHulls.Num();
	for (int32 I = Line; I < ReturningHulls.Num(); ++I) Reserve.Add(ReturningHulls[I]);
	for (int32 I = 0; I < Line; ++I)
	{
		const int32 Rank = I / PerRank;
		const int32 Count = FMath::Min(PerRank, Line - Rank * PerRank);
		const float Side = (I % PerRank - (Count - 1) * 0.5f) * SideStep;
		const FRotator Facing(0.f, CurrentMission == 3 ? (M3Picket - BaseLocation).Rotation().Yaw : 0.f, 0.f);
		const FVector Position = BaseLocation + Facing.RotateVector(FVector(Rear - Rank * RankStep, Side, 0.f));
		AAIShip* Ship = SpawnFleetShip(ReturningHulls[I], EShipFaction::Katuri, Position,
			FRotator(0, CurrentMission == 2 ? 26 : CurrentMission == 3 ? Facing.Yaw : 18, 0), false, true);
		if (!Ship) continue;
		Ship->HomeLocation = Position;
		Ship->Behavior = CurrentMission == 2 ? EAIBehavior::HoldBase : EAIBehavior::Combat;
	}
	InitialAllies = AlliedShips.Num();
}

void AMissionOneDirector::ClearAllShips()
{
	Hazards::Clear(*GetWorld());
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
	for (TActorIterator<ASpacePowerup> It(GetWorld()); It; ++It)
	{
		It->Destroy();
	}
	ResetTrickleSpawner();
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
                                             bool bAlliedObjective, const FString& Callsign, bool bFromBay)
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
	if (!bCutscene && !bFromBay)
	{
		const FVector Spot = SolidRocks::FindClear(GetWorld(), Ship->GetActorLocation(), Ship->GetHullHalfExtents().X + 1500.);
		if (!Spot.Equals(Ship->GetActorLocation(), 1.)) UE_LOG(LogTemp, Display, TEXT("%s moved %.0f cm off a rock at %s"), *Key.ToString(), FVector::Dist(Spot, Ship->GetActorLocation()), *Ship->GetActorLocation().ToCompactString());
		Ship->SetActorLocation(Spot);
	}
	const bool bStoryboard = bSelfReviewMode && ReviewSuite != TEXT("flight");
	if (!bCutscene && !bFromBay && !Ship->IsStationary())
    {
        const auto& Line = Faction == EShipFaction::Katuri ? AlliedShips : HostileShips;
        const int32 Slot = Line.Num() % 3;
        AAIShip* Leader = Slot ? Line[Line.Num()-Slot].Get() : nullptr;
        if (!Leader || Leader->bDestroyed || Leader->IsStationary()) Leader = Ship;
        Ship->SquadLeader = Leader;
        Ship->SquadId = Leader->GetUniqueID();
        Ship->FlankAngle = Leader == Ship ? 0.f : Slot == 1 ? -30.f : 30.f;
    }
    if (bFromBay)
    {
        Ship->SetActorLocation(Location);
    }
    else if (CurrentMission >= 8 && MissionElapsedSec > 0.f && !bCutscene && !bStoryboard && !Ship->IsStationary() &&
             Phase != EMissionPhase::IntroCutscene && !IsCutsceneActive())
    {
        const float GroupDelay = Ship->bIsCarrier || Ship->GetShipLengthCm() > 6000.f ? .8f :
            Ship->GetShipLengthCm() > 3000.f ? .5f : 0.f;
        ASpaceEffectActor::WarpIn(Ship, GroupDelay + .25f * (HostileShips.Num() % 3));
    }
    else if (CurrentMission <= 3 && !Ship->IsStationary() && !bStoryboard && Phase != EMissionPhase::Defeat)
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
	else if (CurrentMission > 3 && !Ship->IsStationary() && Phase != EMissionPhase::IntroCutscene)
	{
		ASpaceEffectActor::SpawnWarpFlash(GetWorld(), Ship->GetActorLocation(), FShipCatalog::FactionAccent(Faction));
	}
	if (!bCutscene && Phase == EMissionPhase::IntroCutscene)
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
	                                false, TEXT(""), true);
	if (Craft)
	{
		Craft->Behavior = EAIBehavior::Combat;
		Craft->MakeCarrierCraft();
		if (Craft->Faction == EShipFaction::Katuri) InitialAllies++;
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

void AMissionOneDirector::LoadFleetHulls(bool bEveryone)
{
	// A hull costs up to 30 ms when its class first appears, so load them all before the battle.
	// The Syrrith and Ozuun only take memory in the missions where they can appear.
	FleetHulls.Reset();
	for (const FShipSpec& Ship : FShipCatalog::GetAll())
	{
		if (!bEveryone && Ship.Faction != EShipFaction::Katuri && Ship.Faction != EShipFaction::Terran) continue;
		if (UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, *Ship.MeshPath))
		{
			Mesh->GetBoundingBox(); // Wait until it is ready.
			FleetHulls.Add(Mesh);
		}
	}
}

void AMissionOneDirector::StartMission(int32 MissionNumber)
{
	LoadFleetHulls(MissionNumber > MissionMenu::Finale && MissionNumber != MissionMenu::School);
	FSpaceGameConfig::Reload();
	const float LateScale = FSpaceGameConfig::Get().LateMissionSpawnScale;
	ClearAllShips();
	ResetScript();
	EpilogueTime = InterludeTime = -1.f;
	InterludeFleet.Reset();
	BossMove = EBossMove::None;
	BossClock = 0.f;
	BossWave = false;
	if (auto* Radio = GetWorld()->GetSubsystem<UCommsSubsystem>()) Radio->Clear();
	if (auto* Command = GetWorld()->GetSubsystem<UFleetCommandSubsystem>()) Command->ClearOrder();
	CurrentMission = FMath::Clamp(MissionNumber, 1, MissionMenu::Total);
	Refits.Remove(MissionMenu::Endless); // Earned again in every run.
	MissionTitle = MissionMenu::Missions[CurrentMission - 1].Name;
	RestoreFleet();
	Phase = EMissionPhase::IntroCutscene;
	PhaseTime = 0.f;
	WaveTime = 0.f;
	MissionElapsedSec = 0.f;
    StationAlertUntil = 0.f;
    StartKills = Kills;
    StartPlayerKills = PlayerKills;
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
	bAceCame = false;
	RefitOffer.Reset();
	NewMedals.Reset();
	BestChain = 0;
	Ace.Reset();
	StoryPhase = EMissionPhase::IntroCutscene;
	Story(TEXT("Intro"), 1.2f);
	bFlagA = bFlagB = bFlagC = bFlagD = bReinforcementsReady = false;
	bAllEscapedNotice = bAlmostClearShown = false;

	switch (CurrentMission)
	{
	case 1:
		BaseLocation = FVector(-18000.f, -10000.f, 0.f);
		CaptionBody = TEXT("Sirius Prime  ·  The Katuri Homeworld");
		break;
	case 2:
		BaseLocation = FVector(-46000.f, -24000.f, 0.f);
		JumpPointLocation = FVector(66000.f, 32000.f, 0.f);
		CaptionBody = TEXT("Additional reinforcements arriving at Sirius Prime");
		break;
	case 3:
		BaseLocation = M3Assault;
		CaptionBody = TEXT("United Fleet border outpost detected");
		break;
	case 4:
		BaseLocation = RS2SectorPos(0.50f, 0.20f);
		JumpPointLocation = BaseLocation;
		CaptionBody = TEXT("Entering the Wolf 359 System");
		break;
	case 5:
		BaseLocation = FVector::ZeroVector;
		CaptionBody = TEXT("Wolf 359 Outer Lines  ·  Terran patrol closing");
		break;
	case 6:
		BaseLocation = RS2SectorPos(0.70f, 0.30f);
		CaptionBody = TEXT("Tarymar  ·  Wolf 359 System Main World");
		break;
	case 7:
		BaseLocation = FVector(-24000.f, 0.f, 0.f);
		JumpPointLocation = FVector(28000.f, 0.f, 0.f);
		CaptionBody = TEXT("Centauri System  ·  Starbase 69 resupply");
		break;
	case 8:
		BaseLocation = FVector(-34000.f * LateScale, 0.f, 0.f);
		CaptionBody = TEXT("Saturn Orbit  ·  Assault on the Terran Home System");
		break;
	case 9:
		BaseLocation = FVector(-40000.f * LateScale, -26000.f * LateScale, 0.f);
		CaptionBody = TEXT("Mars Orbit  ·  United Fleet orbital fortress ring");
		break;
	case 10:
		BaseLocation = FVector(-44000.f * LateScale, 24000.f * LateScale, 0.f);
		CaptionBody = TEXT("Earth Orbit  ·  The day of Katuri revenge");
		break;
	case 11:
		BaseLocation = FVector(-58000.f * LateScale, 0.f, 0.f);
		CaptionBody = TEXT("Proxima Rift  ·  Two grand armadas collide in deep space");
		break;
	case 12:
		BaseLocation = FVector(-62000.f * LateScale, -18000.f * LateScale, 0.f);
		CaptionBody = TEXT("Outer Rim  ·  Apocalypse Outpost total war");
		break;
	default:
		BaseLocation = GetLateMissionBase(CurrentMission);
		CaptionBody = GetLateMissionArrival(CurrentMission);
		break;
	}
	CaptionTitle = MissionTitle;
	ObjectiveText = TEXT("Opening Cutscene");
	ConfigureMissionDropTable(CurrentMission);

	if (TActorIterator<ASpaceEnvironment> EnvIt(GetWorld()); EnvIt)
	{
		EnvIt->SetSectorVisuals(CurrentMission <= MissionMenu::Count ? CurrentMission : CurrentMission == MissionMenu::School ? 1 :
			CurrentMission == MissionMenu::Custom ? GetBattleSector() : bSelfReviewMode ? 8 : FMath::RandRange(1, MissionMenu::Count));
		if (CurrentMission == 2)
		{
			EnvIt->SetJumpPoint(true, JumpPointLocation, FLinearColor(1.0f, 0.82f, 0.28f));
		}
		else if (CurrentMission == 4)
		{
			EnvIt->SetJumpPoint(true, JumpPointLocation, FLinearColor(1.0f, 0.34f, 0.16f));
		}
		else if (CurrentMission == 7 || CurrentMission == SafePassage)
		{
			if (CurrentMission == SafePassage) JumpPointLocation = FVector(56000.f, 0.f, 0.f);
			EnvIt->SetJumpPoint(true, JumpPointLocation, FLinearColor(0.30f, 0.94f, 0.88f));
		}
		else
		{
			EnvIt->SetJumpPoint(false, JumpPointLocation);
		}
	}

	if (AFighterPawn* Player = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0)))
	{
		if (bHasAmmoSnapshot)
		{
			Player->BeamAmmo = SavedBeamAmmo;
			Player->BoltAmmo = SavedBoltAmmo;
			Player->RocketAmmo = SavedRocketAmmo;
			Player->ActiveWeaponMode = EPilotWeaponMode::Pulse;
		}
		else
		{
			SavedBeamAmmo = Player->BeamAmmo;
			SavedBoltAmmo = Player->BoltAmmo;
			SavedRocketAmmo = Player->RocketAmmo;
			bHasAmmoSnapshot = true;
		}
		LoadRecord();
		Player->PilotHull = GetPilotHull();
		Player->ApplyShipByKey(PilotHulls::All[Player->PilotHull].Key);
		Player->Callsign = TEXT("KFS Vengeance");
		Player->Refits = GetRefits();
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
	PlayerKills = 0;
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
	AddBonusGoal();
	for (TActorIterator<AAIShip> It(GetWorld()); It; ++It)
	{
		if (!It->bCutsceneShip) It->SetActorTickEnabled(true);
	}
	if (!CombatTitle.IsEmpty()) CaptionTitle = CombatTitle;
	if (!CombatBody.IsEmpty()) CaptionBody = CombatBody;
	if (AFighterPawn* Player = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0)))
	{
		Player->SetCutsceneControl(false);
		Hazards::Spawn(*GetWorld(), CurrentMission == MissionMenu::Custom ? GetBattleSector() : CurrentMission, Player->GetActorLocation());
		Player->HullMesh->SetVisibility(true, true);
		if (APlayerController* PC = GetWorld()->GetFirstPlayerController())
		{
			PC->SetViewTargetWithBlend(Player, bSelfReviewMode || CurrentMission <= 3 ? 0.f : 0.85f);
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
		// The four Terran groups hold the corners of a 1.3 km sector, out of reach of each other.
		// The assault group arrives 490 m short of the southeast picket, its natural first fight.
		// The other two squads run along the edges meanwhile to regroup at the Outpost.
		const FVector OutpostPos = M3Outpost;
		const TArray<FVector> OutpostLoop = {
			OutpostPos + FVector(-9000.f,  9000.f, 0.f),
			OutpostPos + FVector( 7500.f, 13500.f, 0.f),
			OutpostPos + FVector(-13500.f, -7500.f, 0.f),
		};

		StationGroupLabel = TEXT("TERRAN OUTPOST");
		AAIShip* Outpost = SpawnFleetShip(FName(TEXT("outpost")), EShipFaction::Terran, OutpostPos,
		                                  FRotator(0.f, 135.f, 0.f), false, false, TEXT("Terran Outpost"));
		if (Outpost)
		{
			Outpost->bIsBossOutpost = true;
			Outpost->Behavior = EAIBehavior::StationaryOutpost;
			BossOutpost = Outpost;
			ObjectiveStations.Add(Outpost);
		}

		// Outpost garrison patrolling the 3-waypoint RS2 triangle around the station.
		auto SpawnGarrison = [&](FName Key, const FVector& Offset)
		{
			if (AAIShip* Ship = SpawnFleetShip(Key, EShipFaction::Terran, OutpostPos + Offset,
			                                   FRotator(0.f, -45.f, 0.f), false))
			{
				Ship->Behavior = EAIBehavior::Patrol;
				Ship->HomeLocation = OutpostPos;
				Ship->PatrolWaypoints = OutpostLoop;
			}
		};
		SpawnGarrison(FName(TEXT("lancer")),  FVector(-4500.f,  5000.f, 0.f));
		SpawnGarrison(FName(TEXT("anvil")),   FVector(  400.f,  6800.f, 0.f));
		SpawnFleetShip(TEXT("twinboom"), EShipFaction::Terran, OutpostPos + FVector(-11500.f, 6800.f, 0.f),
		               FRotator(0.f, 135.f, 0.f), false);
		SpawnGarrison(FName(TEXT("corsair")), FVector(-2800.f,  9400.f, 0.f));

		// Two squads converge on the Outpost. The picket circles its own corner until engaged.
		auto SpawnSquad = [&](const FVector& Center, const TArray<TPair<FName, FVector>>& Members, bool bRegroup = true)
		{
			const FRotator TowardOutpost(0.f, (OutpostPos - Center).Rotation().Yaw, 0.f);
			for (const auto& Member : Members)
			{
				if (AAIShip* Ship = SpawnFleetShip(Member.Key, EShipFaction::Terran, Center + Member.Value,
				                                   TowardOutpost, false))
				{
					Ship->Behavior = bRegroup ? EAIBehavior::RegroupAtOutpost : EAIBehavior::Patrol;
					Ship->HomeLocation = bRegroup ? OutpostPos : Center;
					Ship->PatrolWaypoints = bRegroup ? OutpostLoop : TArray<FVector>{
						Center + FVector(6000.f, 2000.f, 0.f), Center + FVector(-5000.f, 7000.f, 0.f), Center + FVector(-4000.f, -5000.f, 0.f) };
				}
			}
		};

		// Southeast picket
		SpawnSquad(M3Picket, {
			{ FName(TEXT("corsair")), FVector(    0.f,     0.f, 0.f) },
			{ FName(TEXT("lancer")),  FVector( 4000.f,     0.f, 0.f) },
			{ FName(TEXT("anvil")),   FVector(    0.f, -4000.f, 0.f) },
			{ FName(TEXT("kestrel")), FVector(    0.f,  4000.f, 0.f) },
			{ FName(TEXT("hornet")),  FVector(-3600.f,     0.f, 0.f) },
		}, false);
		// Southwest squad
		SpawnSquad(FVector(-66000.f, -56000.f, 0.f), {
			{ FName(TEXT("corsair")), FVector(    0.f,     0.f, 0.f) },
			{ FName(TEXT("lancer")),  FVector( 4000.f,     0.f, 0.f) },
			{ FName(TEXT("bulwark")), FVector(    0.f, -4000.f, 0.f) },
			{ FName(TEXT("hornet")),  FVector(-3600.f,     0.f, 0.f) },
		});
		// Northeast squad
		SpawnSquad(FVector(56000.f, 66000.f, 0.f), {
			{ FName(TEXT("corsair")), FVector(    0.f,     0.f, 0.f) },
			{ FName(TEXT("lancer")),  FVector( 4000.f,     0.f, 0.f) },
			{ FName(TEXT("bulwark")), FVector(    0.f, -4000.f, 0.f) },
			{ FName(TEXT("anvil")),   FVector(    0.f,  4000.f, 0.f) },
			{ FName(TEXT("hornet")),  FVector(-3600.f,     0.f, 0.f) },
		});

		// Katuri assault group, drawn up facing the southeast picket.
		const FRotator TowardPicket(0.f, (M3Picket - BaseLocation).Rotation().Yaw, 0.f);
		const TArray<TPair<FName, FVector>> Assault = {
			{ FName(TEXT("manta")),    FVector(-2000.f, -4600.f, 0.f) },
			{ FName(TEXT("nautilus")), FVector( 2400.f,  4200.f, 0.f) },
			{ FName(TEXT("sickle")),   FVector( 5600.f, -3800.f, 0.f) },
			{ FName(TEXT("sickle")),   FVector( 6400.f,  2600.f, 0.f) },
			{ FName(TEXT("scarab")),   FVector( 6200.f,  -600.f, 0.f) },
		};
		InitialAllies = Assault.Num();
		for (const auto& Entry : Assault)
		{
			if (AAIShip* Ally = SpawnFleetShip(Entry.Key, EShipFaction::Katuri, BaseLocation + TowardPicket.RotateVector(Entry.Value), TowardPicket, false, true))
			{
				Ally->Behavior = EAIBehavior::Combat;
			}
		}
		DeployVeterans();
		if (AFighterPawn* Player = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0)))
		{
			const FVector Loc = BaseLocation + TowardPicket.RotateVector(FVector(4800.f, -1800.f, 0.f));
			Player->ResetFlightState(FTransform(TowardPicket, Loc));
			Player->HullMesh->SetVisibility(true, true);
		}
		if (bStartCombatPhase) Phase = EMissionPhase::CombatWave1;
		WaveTime = 0.f;
		CaptionTitle = TEXT("SYSTEM'S EDGE");
		CombatTitle = CaptionTitle;
		CaptionBody = TEXT("Break the picket ahead. Two more squads are regrouping at the outpost, where a Twinboom stands guard.");
		CombatBody = CaptionBody;
		ObjectiveText = TEXT("Break the picket, then destroy the Outpost · Keep one ally alive");
	}
	else if (MissionNumber == 4)
	{
		TransportsTotal = 0;
		TransportsDestroyed = 0;
		TransportsEscaped = 0;
		// RS2 Mission 4 (0.50, 0.20): Allies guard the enemy Jump Point while Atlas transports trickle in from South.
		const TArray<TPair<FName, FVector>> Allies = {
			{ FName(TEXT("scarab")),   BaseLocation + FVector(-5500.f, -6500.f, 0.f) },
			{ FName(TEXT("talon")),    BaseLocation + FVector(-7500.f, -2200.f, 0.f) },
			{ FName(TEXT("nautilus")), BaseLocation + FVector(-6000.f,  2600.f, 0.f) },
			{ FName(TEXT("talon")),    BaseLocation + FVector(-5500.f,  6800.f, 0.f) },
		};
		InitialAllies = Allies.Num();
		for (const auto& Entry : Allies)
		{
			if (AAIShip* Ally = SpawnFleetShip(Entry.Key, EShipFaction::Katuri, Entry.Value, FRotator(0.f, 180.f, 0.f), false, true))
			{
				Ally->Behavior = EAIBehavior::Combat;
			}
		}
		DeployVeterans();
		if (AFighterPawn* Player = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0)))
		{
			Player->ResetFlightState(FTransform(FRotator(0.f, 180.f, 0.f), BaseLocation + FVector(-11500.f, 0.f, 0.f)));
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
		// RS2 Mission 5: Surviving fleet from M4 is ambushed in Wolf 359 (fallback 5-ship wing if launched standalone).
		if (ReturningHulls.Num() > 0)
		{
			DeployVeterans();
		}
		else
		{
			const TArray<TPair<FName, FVector>> FallbackAllies = {
				{ FName(TEXT("nautilus")), BaseLocation + FVector( 1500.f,     0.f, 0.f) },
				{ FName(TEXT("sickle")),   BaseLocation + FVector( 3800.f, -4200.f, 0.f) },
				{ FName(TEXT("talon")),    BaseLocation + FVector( 3800.f,  4200.f, 0.f) },
				{ FName(TEXT("scarab")),   BaseLocation + FVector(-2000.f, -6200.f, 0.f) },
				{ FName(TEXT("scarab")),   BaseLocation + FVector(-2000.f,  6200.f, 0.f) },
			};
			InitialAllies = FallbackAllies.Num();
			for (const auto& Entry : FallbackAllies)
			{
				if (AAIShip* Ally = SpawnFleetShip(Entry.Key, EShipFaction::Katuri, Entry.Value, FRotator::ZeroRotator, false, true))
				{
					Ally->Behavior = EAIBehavior::Combat;
				}
			}
		}
		if (AFighterPawn* Player = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0)))
		{
			Player->ResetFlightState(FTransform(FRotator::ZeroRotator, BaseLocation + FVector(6500.f, 0.f, 0.f)));
			Player->HullMesh->SetVisibility(true, true);
		}
		StartM5Wave(1, bStartCombatPhase);
	}
	else if (MissionNumber == 6)
	{
		// RS2 Mission 6: Tarymar at (0.70, 0.30) guarded by 2 orbital Citadels + 4-waypoint defender loop.
		StationGroupLabel = TEXT("TARYMAR CITADELS");
		const TArray<FVector> CitadelOffsets = {
			FVector( -4500.f, -16500.f, 0.f),
			FVector(-16500.f,  -4500.f, 0.f),
		};
		for (const FVector& Off : CitadelOffsets)
		{
			if (AAIShip* Cit = SpawnFleetShip(FName(TEXT("citadel")), EShipFaction::Katuri, BaseLocation + Off,
			                                  FRotator(0.f, -135.f, 0.f), false, true, TEXT("Tarymar Citadel")))
			{
				Cit->Behavior = EAIBehavior::StationaryOutpost;
				ObjectiveStations.Add(Cit);
				if (!BossOutpost.IsValid()) BossOutpost = Cit;
			}
		}
		const TArray<FVector> DefenseLoop = {
			BaseLocation + FVector(-14000.f, -14000.f, 0.f),
			BaseLocation + FVector(-16500.f,   4500.f, 0.f),
			BaseLocation + FVector(-16500.f, -16500.f, 0.f),
			BaseLocation + FVector(  4500.f, -16500.f, 0.f),
		};
		const TArray<TPair<FName, FVector>> Allies = {
			{ FName(TEXT("nautilus")), BaseLocation + FVector(-12000.f, -10000.f, 0.f) },
			{ FName(TEXT("manta")),    BaseLocation + FVector( -8500.f, -15500.f, 0.f) },
			{ FName(TEXT("sickle")),   BaseLocation + FVector(-15500.f,  -8500.f, 0.f) },
			{ FName(TEXT("talon")),    BaseLocation + FVector(-17500.f, -14500.f, 0.f) },
			{ FName(TEXT("talon")),    BaseLocation + FVector(-11000.f,  -4500.f, 0.f) },
		};
		for (const auto& Entry : Allies)
		{
			if (AAIShip* Ally = SpawnFleetShip(Entry.Key, EShipFaction::Katuri, Entry.Value, FRotator(0.f, -135.f, 0.f), false, true))
			{
				Ally->Behavior = EAIBehavior::Patrol;
				Ally->HomeLocation = BaseLocation;
				Ally->PatrolWaypoints = DefenseLoop;
			}
		}
		DeployVeterans();
		InitialAllies = AlliedShips.Num();
		if (AFighterPawn* Player = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0)))
		{
			Player->ResetFlightState(FTransform(FRotator(0.f, -135.f, 0.f), BaseLocation + FVector(-19000.f, -19000.f, 0.f)));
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
		DeployVeterans();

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
		const FVector TerranOffset = FVector(14000.f, 12000.f, 0.f) * FSpaceGameConfig::Get().LateMissionSpawnScale;
		const TArray<FVector> OutpostLocs = {
			FVector( -2000.f, 24000.f, 0.f) + TerranOffset,
			FVector( 24000.f,  2000.f, 0.f) + TerranOffset,
			FVector( 42000.f, 28000.f, 0.f) + TerranOffset,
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
		SpawnFleetShip(FName(TEXT("bastion")), EShipFaction::Terran, FVector(18000.f,  18000.f, 0.f) + TerranOffset, FRotator(0.f, 215.f, 0.f), false);
		SpawnFleetShip(FName(TEXT("halberd")), EShipFaction::Terran, FVector( 6000.f,   7000.f, 0.f) + TerranOffset, FRotator(0.f, 210.f, 0.f), false);
		SpawnFleetShip(FName(TEXT("lancer")),  EShipFaction::Terran, FVector(18000.f,  -8000.f, 0.f) + TerranOffset, FRotator(0.f, 210.f, 0.f), false);
		SpawnFleetShip(FName(TEXT("lancer")),  EShipFaction::Terran, FVector(32000.f,  16000.f, 0.f) + TerranOffset, FRotator(0.f, 220.f, 0.f), false);
		SpawnFleetShip(FName(TEXT("bulwark")), EShipFaction::Terran, FVector(10000.f,  28000.f, 0.f) + TerranOffset, FRotator(0.f, 200.f, 0.f), false);
		SpawnFleetShip(FName(TEXT("bulwark")), EShipFaction::Terran, FVector(28000.f,  28000.f, 0.f) + TerranOffset, FRotator(0.f, 225.f, 0.f), false);
		SpawnFleetShip(FName(TEXT("hornet")),  EShipFaction::Terran, FVector(-14000.f, 18000.f, 0.f) + TerranOffset, FRotator(0.f, 205.f, 0.f), false);
		SpawnFleetShip(FName(TEXT("hornet")),  EShipFaction::Terran, FVector( 12000.f, -2500.f, 0.f) + TerranOffset, FRotator(0.f, 195.f, 0.f), false);
		SpawnFleetShip(FName(TEXT("dart")),    EShipFaction::Terran, FVector(  2000.f,  -500.f, 0.f) + TerranOffset, FRotator(0.f, 215.f, 0.f), false);
		SpawnFleetShip(FName(TEXT("dart")),    EShipFaction::Terran, FVector( 16000.f, 36000.f, 0.f) + TerranOffset, FRotator(0.f, 225.f, 0.f), false);

		const TArray<TPair<FName, FVector>> Assault = {
			{ FName(TEXT("calyx")),    BaseLocation + FVector(-8000.f,  4500.f, 0.f) },
			{ FName(TEXT("manta")),    BaseLocation + FVector( 2000.f, -6500.f, 0.f) },
			{ FName(TEXT("nautilus")), BaseLocation + FVector( 2500.f,  8500.f, 0.f) },
			{ FName(TEXT("sickle")),   BaseLocation + FVector( 7500.f, -2500.f, 0.f) },
			{ FName(TEXT("sickle")),   BaseLocation + FVector( 7500.f,  5000.f, 0.f) },
			{ FName(TEXT("talon")),    BaseLocation + FVector(10500.f,  1500.f, 0.f) },
		};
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
	else if (MissionNumber == 10)
	{
		StationGroupLabel = TEXT("EARTH DEFENSES");
		const FVector TerranOffset = FVector(16000.f, -10000.f, 0.f) * FSpaceGameConfig::Get().LateMissionSpawnScale;
		AAIShip* Fortress = SpawnFleetShip(FName(TEXT("fortress")), EShipFaction::Terran, FVector(26000.f, -8000.f, 0.f) + TerranOffset,
		                                   FRotator(0.f, 150.f, 0.f), false, false, TEXT("Terran Earth Fortress"));
		if (Fortress)
		{
			Fortress->bIsBossOutpost = true;
			Fortress->Behavior = EAIBehavior::StationaryOutpost;
			BossOutpost = Fortress;
			ObjectiveStations.Add(Fortress);
		}
		AAIShip* OP = SpawnFleetShip(FName(TEXT("outpost")), EShipFaction::Terran, FVector(48000.f, -28000.f, 0.f) + TerranOffset,
		                             FRotator(0.f, 165.f, 0.f), false, false, TEXT("Earth Defense Outpost"));
		if (OP)
		{
			OP->bIsBossOutpost = true;
			OP->Behavior = EAIBehavior::StationaryOutpost;
			ObjectiveStations.Add(OP);
		}

		// Earth Home Fleet (spaced cleanly in a crescent ahead/flanking the Fortress).
		SpawnFleetShip(FName(TEXT("haven")),   EShipFaction::Terran, FVector(22000.f,  12000.f, 0.f) + TerranOffset, FRotator(0.f, 155.f, 0.f), false);
		SpawnFleetShip(FName(TEXT("bastion")), EShipFaction::Terran, FVector( 8000.f,  -2000.f, 0.f) + TerranOffset, FRotator(0.f, 155.f, 0.f), false);
		SpawnFleetShip(FName(TEXT("bastion")), EShipFaction::Terran, FVector(26000.f, -25000.f, 0.f) + TerranOffset, FRotator(0.f, 145.f, 0.f), false);
		SpawnFleetShip(FName(TEXT("halberd")), EShipFaction::Terran, FVector( 4000.f, -13500.f, 0.f) + TerranOffset, FRotator(0.f, 150.f, 0.f), false);
		SpawnFleetShip(FName(TEXT("halberd")), EShipFaction::Terran, FVector(12000.f,   9000.f, 0.f) + TerranOffset, FRotator(0.f, 160.f, 0.f), false);
		SpawnFleetShip(FName(TEXT("lancer")),  EShipFaction::Terran, FVector( 2000.f,   5500.f, 0.f) + TerranOffset, FRotator(0.f, 155.f, 0.f), false);
		SpawnFleetShip(FName(TEXT("lancer")),  EShipFaction::Terran, FVector(36000.f, -15000.f, 0.f) + TerranOffset, FRotator(0.f, 155.f, 0.f), false);
		SpawnFleetShip(FName(TEXT("corsair")), EShipFaction::Terran, FVector( -500.f,  -6000.f, 0.f) + TerranOffset, FRotator(0.f, 150.f, 0.f), false);
		SpawnFleetShip(FName(TEXT("corsair")), EShipFaction::Terran, FVector(14000.f, -21000.f, 0.f) + TerranOffset, FRotator(0.f, 150.f, 0.f), false);
		SpawnFleetShip(TEXT("twinboom"), EShipFaction::Terran, FVector( 7500.f,  14500.f, 0.f) + TerranOffset, FRotator(0.f, 165.f, 0.f), false);
		SpawnFleetShip(TEXT("twinboom"), EShipFaction::Terran, FVector(20000.f, -30000.f, 0.f) + TerranOffset, FRotator(0.f, 145.f, 0.f), false);
		SpawnFleetShip(FName(TEXT("hornet")),  EShipFaction::Terran, FVector( -500.f,   1000.f, 0.f) + TerranOffset, FRotator(0.f, 155.f, 0.f), false);
		SpawnFleetShip(FName(TEXT("hornet")),  EShipFaction::Terran, FVector(11500.f,  -9500.f, 0.f) + TerranOffset, FRotator(0.f, 155.f, 0.f), false);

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
		CaptionBody = TEXT("Twinboom pickets guard the inner orbit. Eliminate the Haven before assaulting the fortress.");
		ObjectiveText = TEXT("Destroy Earth Fortress, Outpost & Home Fleet");
	}
	else if (MissionNumber == 11)
	{
		// Mission 11: Crimson Armada — massive deep-space fleet-vs-fleet engagement (14 local allies + veterans).
		const TArray<TPair<FName, FVector>> Armada = {
			{ FName(TEXT("chrysalis")), BaseLocation + FVector(-10000.f, -18000.f, 0.f) },
			{ FName(TEXT("chrysalis")), BaseLocation + FVector(-10000.f,  18000.f, 0.f) },
			{ FName(TEXT("calyx")),     BaseLocation + FVector( -4000.f, -10000.f, 0.f) },
			{ FName(TEXT("calyx")),     BaseLocation + FVector( -4000.f,  10000.f, 0.f) },
			{ FName(TEXT("manta")),     BaseLocation + FVector(  3000.f, -14000.f, 0.f) },
			{ FName(TEXT("manta")),     BaseLocation + FVector(  3000.f,  14000.f, 0.f) },
			{ FName(TEXT("nautilus")),  BaseLocation + FVector(  4500.f,  -5500.f, 0.f) },
			{ FName(TEXT("nautilus")),  BaseLocation + FVector(  4500.f,      0.f, 0.f) },
			{ FName(TEXT("nautilus")),  BaseLocation + FVector(  4500.f,   5500.f, 0.f) },
			{ FName(TEXT("sickle")),    BaseLocation + FVector( 10500.f, -12000.f, 0.f) },
			{ FName(TEXT("sickle")),    BaseLocation + FVector( 10500.f,      0.f, 0.f) },
			{ FName(TEXT("sickle")),    BaseLocation + FVector( 10500.f,  12000.f, 0.f) },
			{ FName(TEXT("talon")),     BaseLocation + FVector( 13500.f,  -6500.f, 0.f) },
			{ FName(TEXT("talon")),     BaseLocation + FVector( 13500.f,   6500.f, 0.f) },
		};
		for (const auto& Entry : Armada)
		{
			if (AAIShip* Ally = SpawnFleetShip(Entry.Key, EShipFaction::Katuri, Entry.Value, FRotator::ZeroRotator, false, true))
			{
				Ally->Behavior = EAIBehavior::Combat;
			}
		}
		if (AFighterPawn* Player = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0)))
		{
			Player->ResetFlightState(FTransform(FRotator::ZeroRotator, BaseLocation + FVector(16000.f, 0.f, 0.f)));
			Player->HullMesh->SetVisibility(true, true);
		}
		StartM11Wave(1, bStartCombatPhase);
	}
	else if (MissionNumber >= 13)
	{
		SetupLateMission(bStartCombatPhase);
	}
	else // Mission 12: Apocalypse Outpost — colossal twin-fortress total war (16 local allies + veterans vs 58+ hostiles).
	{
		StationGroupLabel = TEXT("APOCALYPSE DEFENSES");
		const float LateScale = FSpaceGameConfig::Get().LateMissionSpawnScale;
		const FVector Center(48000.f * LateScale, 16000.f * LateScale, 0.f);

		const TArray<TPair<FVector, FString>> Fortresses = {
			{ Center + FVector( 8000.f, -15000.f, 0.f), TEXT("Apocalypse Citadel Core") },
			{ Center + FVector( 8000.f,  15000.f, 0.f), TEXT("Apocalypse Bastion Core") },
		};
		for (const auto& Entry : Fortresses)
		{
			if (AAIShip* Fort = SpawnFleetShip(FName(TEXT("fortress")), EShipFaction::Terran, Entry.Key,
			                                   FRotator(0.f, 195.f, 0.f), false, false, Entry.Value))
			{
				Fort->bIsBossOutpost = true;
				Fort->Behavior = EAIBehavior::StationaryOutpost;
				ObjectiveStations.Add(Fort);
				if (!BossOutpost.IsValid()) BossOutpost = Fort;
			}
		}

		const TArray<FVector> OutpostOffsets = {
			FVector(-12000.f, -26000.f, 0.f),
			FVector(-14000.f,      0.f, 0.f),
			FVector(-12000.f,  26000.f, 0.f),
		};
		for (int32 i = 0; i < OutpostOffsets.Num(); ++i)
		{
			if (AAIShip* OP = SpawnFleetShip(FName(TEXT("outpost")), EShipFaction::Terran, Center + OutpostOffsets[i],
			                                 FRotator(0.f, 195.f, 0.f), false, false,
			                                 FString::Printf(TEXT("Apocalypse Outpost %d"), i + 1)))
			{
				OP->bIsBossOutpost = true;
				OP->Behavior = EAIBehavior::StationaryOutpost;
				ObjectiveStations.Add(OP);
			}
		}

		// Opening Terran Supreme Defense Fleet (21 warships + 5 stations = 26 opening hostiles).
		const TArray<TPair<FName, FVector>> OpeningHostiles = {
			{ FName(TEXT("haven")),    FVector(  6000.f, -28000.f, 0.f) },
			{ FName(TEXT("haven")),    FVector(  6000.f,  28000.f, 0.f) },
			{ FName(TEXT("bastion")),  FVector( -6000.f, -18000.f, 0.f) },
			{ FName(TEXT("bastion")),  FVector( -4000.f,      0.f, 0.f) },
			{ FName(TEXT("bastion")),  FVector( -6000.f,  18000.f, 0.f) },
			{ FName(TEXT("lancer")),   FVector(-14000.f, -20000.f, 0.f) },
			{ FName(TEXT("lancer")),   FVector(-12000.f,  -8000.f, 0.f) },
			{ FName(TEXT("lancer")),   FVector(-12000.f,   8000.f, 0.f) },
			{ FName(TEXT("lancer")),   FVector(-14000.f,  20000.f, 0.f) },
			{ FName(TEXT("halberd")),  FVector(-20000.f, -14000.f, 0.f) },
			{ FName(TEXT("halberd")),  FVector(-20000.f,      0.f, 0.f) },
			{ FName(TEXT("halberd")),  FVector(-20000.f,  14000.f, 0.f) },
			{ FName(TEXT("twinboom")), FVector(-24000.f, -22000.f, 0.f) },
			{ FName(TEXT("twinboom")), FVector(-22000.f,   2000.f, 0.f) },
			{ FName(TEXT("twinboom")), FVector(-24000.f,  22000.f, 0.f) },
			{ FName(TEXT("bulwark")),  FVector(-26000.f, -12000.f, 0.f) },
			{ FName(TEXT("bulwark")),  FVector(-26000.f,      0.f, 0.f) },
			{ FName(TEXT("bulwark")),  FVector(-26000.f,  12000.f, 0.f) },
			{ FName(TEXT("corsair")),  FVector(-28000.f, -18000.f, 0.f) },
			{ FName(TEXT("corsair")),  FVector(-28000.f,  -4000.f, 0.f) },
			{ FName(TEXT("corsair")),  FVector(-28000.f,  18000.f, 0.f) },
		};
		for (const auto& Entry : OpeningHostiles)
		{
			const FVector Loc = Center + Entry.Value;
			SpawnFleetShip(Entry.Key, EShipFaction::Terran, Loc,
			               FRotator(0.f, (BaseLocation - Loc).Rotation().Yaw, 0.f), false);
		}

		// Katuri Supreme Invasion Armada (16 new local warships + returning veterans).
		const FRotator TowardFort(0.f, (Center - BaseLocation).Rotation().Yaw, 0.f);
		const TArray<TPair<FName, FVector>> Armada = {
			{ FName(TEXT("chrysalis")), BaseLocation + FVector(-11000.f, -18000.f, 0.f) },
			{ FName(TEXT("chrysalis")), BaseLocation + FVector(-11000.f,  18000.f, 0.f) },
			{ FName(TEXT("calyx")),     BaseLocation + FVector( -4500.f, -11000.f, 0.f) },
			{ FName(TEXT("calyx")),     BaseLocation + FVector( -4500.f,  11000.f, 0.f) },
			{ FName(TEXT("manta")),     BaseLocation + FVector(  2500.f, -15000.f, 0.f) },
			{ FName(TEXT("manta")),     BaseLocation + FVector(  3500.f,      0.f, 0.f) },
			{ FName(TEXT("manta")),     BaseLocation + FVector(  2500.f,  15000.f, 0.f) },
			{ FName(TEXT("nautilus")),  BaseLocation + FVector(  6500.f,  -8500.f, 0.f) },
			{ FName(TEXT("nautilus")),  BaseLocation + FVector(  6500.f,   8500.f, 0.f) },
			{ FName(TEXT("nautilus")),  BaseLocation + FVector(  8000.f,      0.f, 0.f) },
			{ FName(TEXT("sickle")),    BaseLocation + FVector( 12000.f, -13000.f, 0.f) },
			{ FName(TEXT("sickle")),    BaseLocation + FVector( 12000.f,      0.f, 0.f) },
			{ FName(TEXT("sickle")),    BaseLocation + FVector( 12000.f,  13000.f, 0.f) },
			{ FName(TEXT("talon")),     BaseLocation + FVector( 15000.f,  -7500.f, 0.f) },
			{ FName(TEXT("talon")),     BaseLocation + FVector( 15000.f,   1000.f, 0.f) },
			{ FName(TEXT("talon")),     BaseLocation + FVector( 15000.f,   8500.f, 0.f) },
		};
		for (const auto& Entry : Armada)
		{
			if (AAIShip* Ally = SpawnFleetShip(Entry.Key, EShipFaction::Katuri, Entry.Value, TowardFort, false, true))
			{
				Ally->Behavior = EAIBehavior::Combat;
			}
		}
		if (AFighterPawn* Player = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0)))
		{
			Player->ResetFlightState(FTransform(TowardFort, BaseLocation + FVector(16500.f, 4000.f, 0.f)));
			Player->HullMesh->SetVisibility(true, true);
		}
		if (bStartCombatPhase) Phase = EMissionPhase::CombatWave1;
		WaveTime = 0.f;
		CaptionTitle = TEXT("APOCALYPSE OUTPOST");
		CaptionBody = TEXT("All ships, engage! Bring down both Apocalypse Fortresses, three outposts and the Terran reserves.");
		ObjectiveText = TEXT("Destroy Apocalypse Fortresses (2), Outposts (3) & Armadas");
	}
	if (MissionNumber >= 8) DeployVeterans();
	CombatTitle = CaptionTitle;
	CombatBody = CaptionBody;
}

void AMissionOneDirector::StartM1Wave(int32 WaveNumber, bool bSetPhase)
{
	WaveTime = 0.f;
	if (WaveNumber != 1)
	{
		EnterTrickleStage(FMath::Clamp(WaveNumber - 1, 0, TrickleStages.Num() - 1), bSetPhase);
		return;
	}
	if (bSetPhase) Phase = EMissionPhase::CombatWave1;

	// Opening pair of Darts approaches from the far north-east while the RS2 trickle spawner ramps up.
	for (int32 I = 0; I < 2; ++I)
	{
		const FVector Loc = BaseLocation + FVector(56000.f + I * 3200.f, (I == 0 ? -9000.f : 9000.f), 0.f);
		SpawnFleetShip(FName(TEXT("dart")), EShipFaction::Terran, Loc,
		               FRotator(0.f, (BaseLocation - Loc).Rotation().Yaw, 0.f), false);
	}

	// RS2 Mission 1 trickle timeline (gamemission.java:801-810):
	// Stage 1: Dart 1 at a time (~2.8s); Stage 2: +Kestrel/Hornet 1-2 (~4.2s); Stage 3: +Anvil/Corsair 1-2 (~3.8s).
	TArray<FTrickleStage> Stages;
	{
		FTrickleStage S1;
		S1.AddedShips = { { FName(TEXT("dart")), 120 } };
		S1.MinIntervalSec = 2.4f; S1.MaxIntervalSec = 3.2f; S1.MaxGroupSize = 1; S1.StageDurationSec = 10.f;
		S1.BannerTitle = TEXT("DEFEND SIRIUS PRIME");
		S1.BannerBody = TEXT("Darts inbound. Aim at the gold lead ring and slide across green pulses.");
		S1.ObjectiveLabel = TEXT("Protect Sirius Prime defenders · Keep one ally alive");
		Stages.Add(S1);

		FTrickleStage S2;
		S2.AddedShips = { { FName(TEXT("kestrel")), 100 }, { FName(TEXT("hornet")), 75 } };
		S2.MinIntervalSec = 3.6f; S2.MaxIntervalSec = 4.8f; S2.MaxGroupSize = 2; S2.StageDurationSec = 14.f;
		S2.BannerTitle = TEXT("KESTRELS & HORNETS INBOUND");
		S2.BannerBody = TEXT("Hornets carry slow pink boomerang seekers. Shoot incoming fire or dodge their return arc.");
		S2.ObjectiveLabel = TEXT("Hold Sirius Prime · Intercept incoming raiders");
		Stages.Add(S2);

		FTrickleStage S3;
		S3.AddedShips = { { FName(TEXT("anvil")), 100 }, { FName(TEXT("corsair")), 60 } };
		S3.MinIntervalSec = 3.8f; S3.MaxIntervalSec = 4.8f; S3.MaxGroupSize = 2; S3.StageDurationSec = 20.f;
		S3.BannerTitle = TEXT("ANVIL BOMBERS & CORSAIRS");
		S3.BannerBody = TEXT("Heavy assault wings warping in. Collect dropped weapon & shield powerups!");
		S3.ObjectiveLabel = TEXT("Survive the final Terran push · Keep one ally alive");
		Stages.Add(S3);
	}
	// Spawn from North (+X, bit 0) and East (+Y, bit 2) edges away from Sirius Prime.
	BeginTrickleMission((1 << 0) | (1 << 2), Stages, false);
}

void AMissionOneDirector::StartM2Wave(int32 WaveNumber, bool bSetPhase)
{
	WaveTime = 0.f;
	if (WaveNumber != 1)
	{
		EnterTrickleStage(FMath::Clamp(WaveNumber - 1, 0, TrickleStages.Num() - 1), bSetPhase);
		return;
	}
	if (bSetPhase) Phase = EMissionPhase::CombatWave1;

	// Opening interceptors on radar as allies prepare to dispatch 2 at a time to the Jump Point.
	const FVector Mid = FMath::Lerp(BaseLocation, JumpPointLocation, 0.45f);
	SpawnFleetShip(FName(TEXT("hornet")), EShipFaction::Terran, FVector(34000.f, -24000.f, 0.f),
	               FRotator(0.f, (Mid - FVector(34000.f, -24000.f, 0.f)).Rotation().Yaw, 0.f), false);
	SpawnFleetShip(FName(TEXT("dart")), EShipFaction::Terran, FVector(28000.f, 36000.f, 0.f),
	               FRotator(0.f, (Mid - FVector(28000.f, 36000.f, 0.f)).Rotation().Yaw, 0.f), false);

	// RS2 Mission 2 trickle timeline (gamemission.java:919-930): continues until all allies jump!
	TArray<FTrickleStage> Stages;
	{
		FTrickleStage S1;
		S1.AddedShips = { { FName(TEXT("hornet")), 180 }, { FName(TEXT("dart")), 100 } };
		S1.MinIntervalSec = 2.6f; S1.MaxIntervalSec = 3.4f; S1.MaxGroupSize = 1; S1.StageDurationSec = 10.f;
		S1.BannerTitle = TEXT("ESCORT TO JUMP POINT");
		S1.BannerBody = TEXT("Allies dispatch in pairs to the Jump Point. At least one ship must survive!");
		S1.ObjectiveLabel = TEXT("Escort allies to the Jump Point · Clear raiders");
		Stages.Add(S1);

		FTrickleStage S2;
		S2.AddedShips = { { FName(TEXT("anvil")), 100 }, { FName(TEXT("kestrel")), 80 } };
		S2.MinIntervalSec = 3.8f; S2.MaxIntervalSec = 5.0f; S2.MaxGroupSize = 2; S2.StageDurationSec = 24.f;
		S2.BannerTitle = TEXT("ANVIL SQUADRONS CLOSING");
		S2.BannerBody = TEXT("Bombers trying to sever the convoy corridor. Keep the Jump Point clear!");
		S2.ObjectiveLabel = TEXT("Hold the Jump Point corridor");
		Stages.Add(S2);

		FTrickleStage S3;
		S3.AddedShips = { { FName(TEXT("corsair")), 80 } };
		S3.MinIntervalSec = 3.4f; S3.MaxIntervalSec = 4.6f; S3.MaxGroupSize = 2; S3.StageDurationSec = 0.f; // Runs until all allies jump!
		S3.BannerTitle = TEXT("FINAL RAIDER PUSH");
		S3.BannerBody = TEXT("Cover the last allied ships until everyone makes the jump!");
		S3.ObjectiveLabel = TEXT("Get remaining allies through the Jump Point");
		Stages.Add(S3);
	}
	BeginTrickleMission((1 << 0) | (1 << 2), Stages, false);
}

void AMissionOneDirector::StartM4Wave(int32 WaveNumber, bool bSetPhase)
{
	WaveTime = 0.f;
	if (WaveNumber != 1)
	{
		EnterTrickleStage(FMath::Clamp(WaveNumber - 1, 0, TrickleStages.Num() - 1), bSetPhase);
		return;
	}
	if (bSetPhase) Phase = EMissionPhase::CombatWave1;

	// Opening pair of Atlas transports entering from the South edge toward the northern Jump Point.
	for (int32 I = 0; I < 2; ++I)
	{
		const FVector Loc(-42000.f, (I == 0 ? -12000.f : 12000.f), 0.f);
		const FRotator Facing(0.f, (JumpPointLocation - Loc).Rotation().Yaw, 0.f);
		if (AAIShip* Tr = SpawnFleetShip(FName(TEXT("atlas")), EShipFaction::Terran, Loc, Facing, false, false, TEXT("Terran Transport")))
		{
			Tr->Behavior = EAIBehavior::TransportRun;
			Tr->JumpPointLocation = JumpPointLocation;
			TransportsTotal++;
		}
	}

	// RS2 Mission 4 trickle timeline (gamemission.java:1219-1226): continuous escalating stream of Atlas transports from South!
	TArray<FTrickleStage> Stages;
	{
		FTrickleStage S1;
		S1.AddedShips = { { FName(TEXT("atlas")), 100 } };
		S1.MinIntervalSec = 2.6f; S1.MaxIntervalSec = 3.1f; S1.MaxGroupSize = 1; S1.StageDurationSec = 12.f;
		S1.BannerTitle = TEXT("TRANSPORT ALLEY");
		S1.BannerBody = TEXT("Prevent every Terran Atlas transport from reaching the Jump Point!");
		S1.ObjectiveLabel = TEXT("Destroy EVERY Atlas transport before it jumps");
		Stages.Add(S1);

		FTrickleStage S2;
		S2.MinIntervalSec = 2.7f; S2.MaxIntervalSec = 3.2f; S2.MaxGroupSize = 1; S2.StageDurationSec = 18.f;
		S2.BannerTitle = TEXT("WESTERN ESCORT");
		S2.BannerBody = TEXT("A Kestrel is flanking the convoy. Keep the nearest Atlas in your sights.");
		S2.ObjectiveLabel = TEXT("Block the Jump Point · Zero transports may escape");
		Stages.Add(S2);

		FTrickleStage S3;
		S3.MinIntervalSec = 2.1f; S3.MaxIntervalSec = 2.6f; S3.MaxGroupSize = 1; S3.StageDurationSec = 24.f;
		S3.BannerTitle = TEXT("FINAL TRANSPORT RUSH");
		S3.BannerBody = TEXT("A Corsair covers the last transports from the east. Clear the lane and its escorts.");
		S3.ObjectiveLabel = TEXT("Stop every Atlas and clear the escorts");
		Stages.Add(S3);
	}
	// Spawn from South edge (-X, bit 1) toward JumpPointLocation at North (+28800, 0).
	BeginTrickleMission((1 << 1), Stages, true);
}

void AMissionOneDirector::StartM5Wave(int32 WaveNumber, bool bSetPhase)
{
	WaveTime = 0.f;
	if (WaveNumber != 1)
	{
		EnterTrickleStage(FMath::Clamp(WaveNumber - 1, 0, TrickleStages.Num() - 1), bSetPhase);
		return;
	}
	if (bSetPhase) Phase = EMissionPhase::CombatWave1;

	// Opening vanguard closing from 3 directions.
	const FName Openers[3] = { FName(TEXT("hornet")), FName(TEXT("twinboom")), FName(TEXT("twinboom")) };
	const FVector OpenerLocs[3] = { FVector(42000.f, 0.f, 0.f), FVector(12000.f, 42000.f, 0.f), FVector(12000.f, -42000.f, 0.f) };
	for (int32 I = 0; I < 3; ++I)
	{
		SpawnFleetShip(Openers[I], EShipFaction::Terran, OpenerLocs[I],
		               FRotator(0.f, (BaseLocation - OpenerLocs[I]).Rotation().Yaw, 0.f), false);
	}

	// RS2 Mission 5 trickle timeline (gamemission.java:1331-1343): 3 surrounding edges (North, East, West).
	TArray<FTrickleStage> Stages;
	{
		FTrickleStage S1;
		S1.AddedShips = {
			{ FName(TEXT("corsair")), 100 }, { FName(TEXT("hornet")), 100 },
			{ FName(TEXT("kestrel")), 100 }, { FName(TEXT("anvil")),  100 },
		};
		S1.MinIntervalSec = 3.2f; S1.MaxIntervalSec = 3.8f; S1.MaxGroupSize = 1; S1.StageDurationSec = 12.f;
		S1.BannerTitle = TEXT("SIEGE LINES");
		S1.BannerBody = TEXT("Twinbooms on both flanks. Break toward one wing to avoid their crossfire.");
		S1.ObjectiveLabel = TEXT("Destroy all incoming enemies · Keep one ally alive");
		Stages.Add(S1);

		FTrickleStage S2;
		S2.AddedShips = { { FName(TEXT("bulwark")), 150 } };
		S2.MinIntervalSec = 2.8f; S2.MaxIntervalSec = 3.4f; S2.MaxGroupSize = 1; S2.StageDurationSec = 16.f;
		S2.BannerTitle = TEXT("BULWARK HEAVY FIGHTERS");
		S2.BannerBody = TEXT("Rocket wings entering Wolf 359. Intercept their volleys before they reach the fleet.");
		S2.ObjectiveLabel = TEXT("Hold the Wolf 359 line · Shoot down incoming rockets");
		Stages.Add(S2);

		FTrickleStage S3;
		S3.AddedShips = { { FName(TEXT("lancer")), 200 } };
		S3.MinIntervalSec = 2.4f; S3.MaxIntervalSec = 3.0f; S3.MaxGroupSize = 1; S3.StageDurationSec = 28.f;
		S3.BannerTitle = TEXT("LANCER DESTROYERS INBOUND");
		S3.BannerBody = TEXT("United Fleet destroyers warping in to break our strike group!");
		S3.ObjectiveLabel = TEXT("Repel the Lancer destroyers · Keep one ally alive");
		Stages.Add(S3);
	}
	BeginTrickleMission((1 << 0) | (1 << 2) | (1 << 3), Stages, false);
}

void AMissionOneDirector::StartM6Wave(int32 WaveNumber, bool bSetPhase)
{
	WaveTime = 0.f;
	if (WaveNumber != 1)
	{
		EnterTrickleStage(FMath::Clamp(WaveNumber - 1, 0, TrickleStages.Num() - 1), bSetPhase);
		return;
	}
	if (bSetPhase) Phase = EMissionPhase::CombatWave1;

	// Opening siege vanguard advancing from far South & West toward Tarymar (+19200, +19200).
	const float LateScale = FSpaceGameConfig::Get().LateMissionSpawnScale;
	const FName Openers[3] = { FName(TEXT("lancer")), FName(TEXT("bulwark")), FName(TEXT("corsair")) };
	const FVector OpenerLocs[3] = {
		FVector(-52000.f, -36000.f, 0.f) * LateScale,
		FVector(-36000.f, -54000.f, 0.f) * LateScale,
		FVector(-56000.f, -10000.f, 0.f) * LateScale
	};
	for (int32 I = 0; I < 3; ++I)
	{
		SpawnFleetShip(Openers[I], EShipFaction::Terran, OpenerLocs[I],
		               FRotator(0.f, (BaseLocation - OpenerLocs[I]).Rotation().Yaw, 0.f), false);
	}

	// RS2 Mission 6 trickle timeline (gamemission.java:1466-1478): heavy siege pool from South & West!
	TArray<FTrickleStage> Stages;
	{
		FTrickleStage S1;
		S1.AddedShips = {
			{ FName(TEXT("anvil")), 120 }, { FName(TEXT("bulwark")), 80 },
			{ FName(TEXT("corsair")), 100 }, { FName(TEXT("kestrel")), 100 },
		};
		S1.MinIntervalSec = 2.8f; S1.MaxIntervalSec = 3.4f; S1.MaxGroupSize = 1; S1.StageDurationSec = 14.f;
		S1.BannerTitle = TEXT("DESPERATE TIMES  —  DEFEND TARYMAR");
		S1.BannerBody = TEXT("Bombers are approaching the two Citadels. Keep at least one station operational.");
		S1.ObjectiveLabel = TEXT("Defend at least one Tarymar Citadel");
		Stages.Add(S1);

		FTrickleStage S2;
		S2.AddedShips = { { TEXT("lancer"), 120 }, { TEXT("halberd"), 100 } };
		S2.MinIntervalSec = 2.4f; S2.MaxIntervalSec = 3.0f; S2.MaxGroupSize = 1; S2.StageDurationSec = 20.f;
		S2.BannerTitle = TEXT("SIEGE INTENSIFYING");
		S2.BannerBody = TEXT("Halberds and Lancers are closing from the south and west.");
		S2.ObjectiveLabel = TEXT("Hold Tarymar against the Terran siege");
		Stages.Add(S2);

		FTrickleStage S3;
		S3.AddedShips = { { TEXT("bastion"), 175 } };
		S3.MinIntervalSec = 2.5f; S3.MaxIntervalSec = 3.1f; S3.MaxGroupSize = 1; S3.StageDurationSec = 30.f;
		S3.BannerTitle = TEXT("FINAL ASSAULT ON TARYMAR");
		S3.BannerBody = TEXT("Break the last Terran siege push — Tarymar cannot fall!");
		S3.ObjectiveLabel = TEXT("Clear the remaining United Fleet siege ships");
		Stages.Add(S3);
	}
	// Spawn from South (-X, bit 1) and West (-Y, bit 3) edges advancing toward Tarymar (+19200, +19200).
	BeginTrickleMission((1 << 1) | (1 << 3), Stages, false);
}

void AMissionOneDirector::StartM7Wave(int32 WaveNumber, bool bSetPhase)
{
	WaveTime = 0.f;
	const float LateScale = FSpaceGameConfig::Get().LateMissionSpawnScale;
	auto SpawnRaiders = [this, LateScale](FName Key, int32 Count, const FVector& Center, float SpreadX)
	{
		const FVector ScaledCenter(Center.X, Center.Y * LateScale, Center.Z);
		for (int32 i = 0; i < Count; ++i)
		{
			const float T = Count > 1 ? (static_cast<float>(i) / (Count - 1) - 0.5f) * 2.f : 0.f;
			const FVector Loc = ScaledCenter + FVector(T * SpreadX, FMath::FRandRange(-2000.f, 2000.f), 0.f);
			SpawnFleetShip(Key, EShipFaction::Terran, Loc, FRotator(0.f, (FVector(0.f, 0.f, 0.f) - Loc).Rotation().Yaw, 0.f), false);
		}
	};

	if (WaveNumber == 1)
	{
		if (bSetPhase) Phase = EMissionPhase::CombatWave1;
		CaptionTitle = TEXT("STARBASE 69  —  WAVE 1 / 3");
		CaptionBody = TEXT("Protect the Nymph supply transports en route to Starbase 69!");
		ObjectiveText = TEXT("Escort 12 transports (max 6 losses) · Wave 1/3");
		SpawnRaiders(FName(TEXT("corsair")), 2, FVector(  4000.f, -54000.f, 0.f), 7500.f);
		SpawnRaiders(FName(TEXT("bulwark")), 2, FVector(  8000.f,  54000.f, 0.f), 7500.f);
		SpawnRaiders(FName(TEXT("kestrel")), 3, FVector(-12000.f,  52000.f, 0.f), 9000.f);
	}
	else if (WaveNumber == 2)
	{
		if (bSetPhase) Phase = EMissionPhase::CombatWave2;
		CaptionTitle = TEXT("WAVE 2 / 3  —  RAIDERS CLOSING");
		CaptionBody = TEXT("Twinbooms are diving on the supply lane from the north. Screen the Nymphs.");
		ObjectiveText = TEXT("Defend convoy & Starbase 69 (Wave 2/3)");
		SpawnRaiders(FName(TEXT("bastion")), 2, FVector(12000.f, -58000.f, 0.f), 9500.f);
		SpawnRaiders(TEXT("twinboom"), 2, FVector(48000.f, -28000.f, 0.f), 5000.f);
		SpawnRaiders(FName(TEXT("corsair")), 3, FVector(20000.f,  56000.f, 0.f), 9500.f);
	}
	else
	{
		if (bSetPhase) Phase = EMissionPhase::CombatWave3;
		CaptionTitle = TEXT("WAVE 3 / 3  —  FINAL INTERCEPT");
		CaptionBody = TEXT("Heavy United Fleet task group targeting Starbase 69!");
		ObjectiveText = TEXT("Finish escorting & destroy raiders (3/3)");
		SpawnRaiders(FName(TEXT("bastion")), 2, FVector(  8000.f,  60000.f, 0.f), 10000.f);
		SpawnRaiders(FName(TEXT("halberd")), 2, FVector(  2000.f, -60000.f, 0.f), 9000.f);
		SpawnRaiders(FName(TEXT("bulwark")), 3, FVector( 18000.f, -56000.f, 0.f), 9500.f);
		SpawnRaiders(FName(TEXT("kestrel")), 2, FVector(-14000.f, -54000.f, 0.f), 8000.f);
	}
	if (bSetPhase && !bSelfReviewMode)
	{
		UBattleAudio::PlayLocal(GetWorld(), TEXT("WaveAlert"), 0.19f, 0.65f);
		UBattleAudio::Sting(GetWorld(), TEXT("StingWave"));
	}
}

void AMissionOneDirector::StartM8Wave(int32 WaveNumber, bool bSetPhase)
{
	WaveTime = 0.f;
	const float LateScale = FSpaceGameConfig::Get().LateMissionSpawnScale;
	auto SpawnEast = [this, LateScale](FName Key, int32 Count, float Dist, float CenterAngleDeg, float SpreadDeg)
	{
		const float ScaledDist = Dist * LateScale;
		for (int32 i = 0; i < Count; ++i)
		{
			const float T = Count > 1 ? (static_cast<float>(i) / (Count - 1) - 0.5f) : 0.f;
			const float Angle = FMath::DegreesToRadians(CenterAngleDeg + T * SpreadDeg);
			const FVector Loc = FVector(FMath::Cos(Angle) * ScaledDist, FMath::Sin(Angle) * ScaledDist, 0.f);
			SpawnFleetShip(Key, EShipFaction::Terran, Loc, FRotator(0.f, (BaseLocation - Loc).Rotation().Yaw, 0.f), false);
		}
	};

	if (WaveNumber == 1)
	{
		if (bSetPhase) Phase = EMissionPhase::CombatWave1;
		CaptionTitle = TEXT("CARRIER BATTLE  —  WAVE 1 / 3");
		CaptionBody = TEXT("Two Twinbooms lead the Haven group. Kill the carrier to cut off its fighter launches.");
		ObjectiveText = TEXT("Destroy Terran carrier task force (1/3)");
		SpawnEast(FName(TEXT("haven")),   1, 50000.f,   0.f,  0.f);
		SpawnEast(FName(TEXT("halberd")), 1, 48000.f,  18.f,  0.f);
		SpawnEast(FName(TEXT("corsair")), 3, 45000.f, -14.f, 28.f);
		SpawnEast(TEXT("twinboom"), 2, 40000.f, 0.f, 46.f);
	}
	else if (WaveNumber == 2)
	{
		if (bSetPhase) Phase = EMissionPhase::CombatWave2;
		CaptionTitle = TEXT("WAVE 2 / 3  —  CARRIER REINFORCEMENTS");
		CaptionBody = TEXT("Second Haven carrier & Bastion battleship jumping in!");
		ObjectiveText = TEXT("Destroy Terran carrier group (2/3)");
		SpawnEast(FName(TEXT("haven")),   1, 56000.f, -18.f,  0.f);
		SpawnEast(FName(TEXT("bastion")), 1, 54000.f,  16.f,  0.f);
		SpawnEast(FName(TEXT("halberd")), 2, 51000.f,   4.f, 24.f);
		SpawnEast(FName(TEXT("corsair")), 3, 48000.f, -24.f, 30.f);
	}
	else
	{
		if (bSetPhase) Phase = EMissionPhase::CombatWave3;
		CaptionTitle = TEXT("WAVE 3 / 3  —  SATURN FINAL CLASH");
		CaptionBody = TEXT("Full United Fleet carrier armada committed!");
		ObjectiveText = TEXT("Shatter Saturn carrier fleet (3/3)");
		SpawnEast(FName(TEXT("haven")),   2, 60000.f,   0.f, 32.f);
		SpawnEast(FName(TEXT("bastion")), 2, 58000.f,  12.f, 28.f);
		SpawnEast(FName(TEXT("halberd")), 2, 55000.f, -14.f, 24.f);
		SpawnEast(TEXT("twinboom"), 2, 48000.f, 0.f, 72.f);
	}
	if (bSetPhase && !bSelfReviewMode)
	{
		UBattleAudio::PlayLocal(GetWorld(), TEXT("WaveAlert"), 0.19f, 0.65f);
		UBattleAudio::Sting(GetWorld(), TEXT("StingWave"));
	}
}

void AMissionOneDirector::StartM9Reinforcements()
{
	Phase = EMissionPhase::CombatWave2;
	WaveTime = 0.f;
	CaptionTitle = TEXT("MARS GARRISON REINFORCED");
	CaptionBody = TEXT("Twinboom reserves are closing from the east. Break their crossfire before returning to the outposts.");
	ObjectiveText = TEXT("Destroy all 3 Mars Outposts & reserves");
	const FVector TerranOffset = FVector(14000.f, 12000.f, 0.f) * FSpaceGameConfig::Get().LateMissionSpawnScale;
	SpawnFleetShip(FName(TEXT("halberd")), EShipFaction::Terran, FVector(46000.f, 32000.f, 0.f) + TerranOffset, FRotator(0.f, 220.f, 0.f), false);
	SpawnFleetShip(FName(TEXT("lancer")),  EShipFaction::Terran, FVector(44000.f, 24000.f, 0.f) + TerranOffset, FRotator(0.f, 215.f, 0.f), false);
	SpawnFleetShip(TEXT("twinboom"), EShipFaction::Terran, FVector(42000.f, 38000.f, 0.f) + TerranOffset, FRotator(0.f, 225.f, 0.f), false);
	SpawnFleetShip(TEXT("twinboom"), EShipFaction::Terran, FVector(40000.f, 18000.f, 0.f) + TerranOffset, FRotator(0.f, 210.f, 0.f), false);
	SpawnFleetShip(FName(TEXT("corsair")), EShipFaction::Terran, FVector(48000.f, 28000.f, 0.f) + TerranOffset, FRotator(0.f, 220.f, 0.f), false);
	SpawnFleetShip(FName(TEXT("corsair")), EShipFaction::Terran, FVector(38000.f, 40000.f, 0.f) + TerranOffset, FRotator(0.f, 225.f, 0.f), false);
	if (!bSelfReviewMode)
	{
		UBattleAudio::PlayLocal(GetWorld(), TEXT("WaveAlert"), 0.19f, 0.65f);
		UBattleAudio::Sting(GetWorld(), TEXT("StingWave"));
	}
}

void AMissionOneDirector::StartM10Reinforcements()
{
	Phase = EMissionPhase::CombatWave2;
	WaveTime = 0.f;
	CaptionTitle = TEXT("EARTH HOME RESERVE ARRIVING");
	CaptionBody = TEXT("Final Terran capital reserves breaking over Earth's horizon!");
	ObjectiveText = TEXT("Finish Earth Fortress & Home Fleet");
	const FVector TerranOffset = FVector(16000.f, -10000.f, 0.f) * FSpaceGameConfig::Get().LateMissionSpawnScale;
	SpawnFleetShip(FName(TEXT("bastion")), EShipFaction::Terran, FVector(46000.f, -24000.f, 0.f) + TerranOffset, FRotator(0.f, 155.f, 0.f), false);
	SpawnFleetShip(FName(TEXT("halberd")), EShipFaction::Terran, FVector(44000.f, -12000.f, 0.f) + TerranOffset, FRotator(0.f, 160.f, 0.f), false);
	SpawnFleetShip(FName(TEXT("lancer")),  EShipFaction::Terran, FVector(42000.f, -30000.f, 0.f) + TerranOffset, FRotator(0.f, 150.f, 0.f), false);
	SpawnFleetShip(FName(TEXT("bulwark")), EShipFaction::Terran, FVector(40000.f,  -6000.f, 0.f) + TerranOffset, FRotator(0.f, 165.f, 0.f), false);
	SpawnFleetShip(FName(TEXT("bulwark")), EShipFaction::Terran, FVector(48000.f, -18000.f, 0.f) + TerranOffset, FRotator(0.f, 155.f, 0.f), false);
	if (!bSelfReviewMode)
	{
		UBattleAudio::PlayLocal(GetWorld(), TEXT("WaveAlert"), 0.19f, 0.65f);
		UBattleAudio::Sting(GetWorld(), TEXT("StingWave"));
	}
}

void AMissionOneDirector::StartM11Wave(int32 WaveNumber, bool bSetPhase)
{
	WaveTime = 0.f;
	const float LateScale = FSpaceGameConfig::Get().LateMissionSpawnScale;
	auto SpawnLine = [this, LateScale](FName Key, int32 Count, float XPos, float YSpan, float YCenter = 0.f)
	{
		for (int32 i = 0; i < Count; ++i)
		{
			const float T = Count > 1 ? (static_cast<float>(i) / (Count - 1) - 0.5f) * 2.f : 0.f;
			const FVector Loc(XPos * LateScale, YCenter + T * YSpan, 0.f);
			SpawnFleetShip(Key, EShipFaction::Terran, Loc,
			               FRotator(0.f, (BaseLocation - Loc).Rotation().Yaw, 0.f), false);
		}
	};

	if (WaveNumber == 1)
	{
		if (bSetPhase) Phase = EMissionPhase::CombatWave1;
		CaptionTitle = TEXT("CRIMSON ARMADA  —  WAVE 1 / 3");
		CaptionBody = TEXT("Massive Terran fleet emerging across the Proxima Rift! Break their carriers and capital line.");
		ObjectiveText = TEXT("Shatter Terran Combined Armada (Wave 1/3)");
		SpawnLine(FName(TEXT("haven")),    2, 66000.f, 22000.f);
		SpawnLine(FName(TEXT("bastion")),  3, 58000.f, 26000.f);
		SpawnLine(FName(TEXT("lancer")),   3, 52000.f, 30000.f);
		SpawnLine(FName(TEXT("halberd")),  3, 48000.f, 24000.f);
		SpawnLine(TEXT("twinboom"),        3, 44000.f, 32000.f);
		SpawnLine(FName(TEXT("bulwark")),  4, 42000.f, 28000.f);
		SpawnLine(FName(TEXT("corsair")),  4, 46000.f, 34000.f);
	}
	else if (WaveNumber == 2)
	{
		if (bSetPhase) Phase = EMissionPhase::CombatWave2;
		CaptionTitle = TEXT("WAVE 2 / 3  —  FLANKING CARRIER ARMADA");
		CaptionBody = TEXT("Second Terran fleet jumping in on both flanks with Havens, Bastions and Twinbooms!");
		ObjectiveText = TEXT("Destroy Terran flanking armada (Wave 2/3)");
		SpawnLine(FName(TEXT("haven")),    2, 70000.f, 32000.f);
		SpawnLine(FName(TEXT("bastion")),  2, 62000.f, 26000.f);
		SpawnLine(FName(TEXT("lancer")),   3, 56000.f, 34000.f);
		SpawnLine(FName(TEXT("halberd")),  3, 54000.f, 26000.f);
		SpawnLine(TEXT("twinboom"),        2, 50000.f, 36000.f);
		SpawnLine(FName(TEXT("anvil")),    2, 52000.f, 18000.f);
	}
	else
	{
		if (bSetPhase) Phase = EMissionPhase::CombatWave3;
		CaptionTitle = TEXT("WAVE 3 / 3  —  CRIMSON CLIMAX");
		CaptionBody = TEXT("Final Terran heavy battle group committed to the rift — finish them all!");
		ObjectiveText = TEXT("Annihilate final Terran armada (Wave 3/3)");
		SpawnLine(FName(TEXT("haven")),    1, 72000.f,     0.f);
		SpawnLine(FName(TEXT("bastion")),  3, 64000.f, 28000.f);
		SpawnLine(FName(TEXT("lancer")),   3, 58000.f, 32000.f);
		SpawnLine(TEXT("twinboom"),        3, 52000.f, 34000.f);
		SpawnLine(FName(TEXT("hornet")),   4, 50000.f, 30000.f);
	}
	if (bSetPhase && !bSelfReviewMode)
	{
		UBattleAudio::PlayLocal(GetWorld(), TEXT("WaveAlert"), 0.19f, 0.65f);
		UBattleAudio::Sting(GetWorld(), TEXT("StingWave"));
	}
}

void AMissionOneDirector::StartM12Reinforcements(int32 WaveNumber)
{
	WaveTime = 0.f;
	const float LateScale = FSpaceGameConfig::Get().LateMissionSpawnScale;
	const FVector Center(48000.f * LateScale, 16000.f * LateScale, 0.f);
	auto SpawnArc = [this, Center](FName Key, int32 Count, float OffsetX, float YSpan)
	{
		for (int32 i = 0; i < Count; ++i)
		{
			const float T = Count > 1 ? (static_cast<float>(i) / (Count - 1) - 0.5f) * 2.f : 0.f;
			const FVector Loc = Center + FVector(OffsetX, T * YSpan, 0.f);
			SpawnFleetShip(Key, EShipFaction::Terran, Loc,
			               FRotator(0.f, (BaseLocation - Loc).Rotation().Yaw, 0.f), false);
		}
	};

	if (WaveNumber == 2)
	{
		Phase = EMissionPhase::CombatWave2;
		CaptionTitle = TEXT("APOCALYPSE RESERVE ARMADA");
		CaptionBody = TEXT("Massive Terran carrier and battleship reserves warping behind the fortresses!");
		ObjectiveText = TEXT("Destroy Apocalypse Fortresses, Outposts & Reserve Armada");
		SpawnArc(FName(TEXT("haven")),    2, 26000.f, 26000.f);
		SpawnArc(FName(TEXT("bastion")),  3, 20000.f, 30000.f);
		SpawnArc(FName(TEXT("lancer")),   3, 16000.f, 34000.f);
		SpawnArc(FName(TEXT("halberd")),  3, 14000.f, 24000.f);
		SpawnArc(TEXT("twinboom"),        3, 10000.f, 36000.f);
		SpawnArc(FName(TEXT("anvil")),    2, 18000.f, 16000.f);
	}
	else
	{
		Phase = EMissionPhase::CombatWave3;
		CaptionTitle = TEXT("APOCALYPSE LAST STAND");
		CaptionBody = TEXT("Every remaining Terran capital ship is converging on the outpost — crush them!");
		ObjectiveText = TEXT("Finish Apocalypse Outpost & every last Terran ship");
		SpawnArc(FName(TEXT("bastion")),  2, 24000.f, 22000.f);
		SpawnArc(FName(TEXT("lancer")),   4, 18000.f, 34000.f);
		SpawnArc(FName(TEXT("halberd")),  3, 14000.f, 26000.f);
		SpawnArc(TEXT("twinboom"),        3, 12000.f, 34000.f);
		SpawnArc(FName(TEXT("bulwark")),  4, 10000.f, 30000.f);
	}
	if (!bSelfReviewMode)
	{
		UBattleAudio::PlayLocal(GetWorld(), TEXT("WaveAlert"), 0.19f, 0.65f);
		UBattleAudio::Sting(GetWorld(), TEXT("StingWave"));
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
	const FVector OutpostPos = M3Outpost;
	const FVector GroupAPos = M3Picket;

	if (!bFlagA)
	{
		bFlagA = true;
		SetupMissionCombat(3, false);
	}
	if (PhaseTime < 5.5f)
	{
		CaptionTitle = MissionTitle;
		CaptionBody = TEXT("This United Fleet Outpost on the edge of the system must be destroyed.");
		SetOverheadCamera(OutpostPos, FMath::Lerp(56000.f, 40000.f, FMath::SmoothStep(0.f, 5.5f, PhaseTime)));
		return;
	}
	if (PhaseTime < 10.5f)
	{
		CaptionTitle = TEXT("JUMP SIGNATURES DETECTED");
		CaptionBody = TEXT("Two squads are falling back on the outpost. A picket holds the near corner.");
		const float Pan = FMath::SmoothStep(6.f, 10.5f, PhaseTime);
		SetOverheadCamera(FMath::Lerp(OutpostPos, GroupAPos, Pan), 42000.f + 26000.f * FMath::Sin(PI * Pan));
		return;
	}
	if (PhaseTime < 15.f)
	{
		CaptionTitle = TEXT("KATURI ASSAULT GROUP");
		CaptionBody = FString::Printf(TEXT("%d veterans join five fresh ships. Break the picket, then bring down the outpost."), ReturningHulls.Num());
		const float Pan = FMath::SmoothStep(10.5f, 15.f, PhaseTime);
		SetOverheadCamera(FMath::Lerp(GroupAPos, BaseLocation, Pan), 72000.f - 32000.f * Pan);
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
		CaptionBody = TEXT("Twinbooms on both flanks. Break toward one side and keep an ally alive.");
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
		CaptionBody = TEXT("Hold off the United Fleet advance!\nKeep at least one orbital Citadel intact.");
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
		CaptionBody = TEXT("Slip past the Twinboom screen and hit the Haven before its next launch.");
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
		SetOverheadCamera(FVector(20000.f, 12000.f, 0.f) + FVector(14000.f, 12000.f, 0.f) * FSpaceGameConfig::Get().LateMissionSpawnScale, 68000.f);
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
		SetOverheadCamera(FVector(18000.f, -10000.f, 0.f) + FVector(16000.f, -10000.f, 0.f) * FSpaceGameConfig::Get().LateMissionSpawnScale, 68000.f);
		return;
	}
	if (PhaseTime < 11.0f)
	{
		CaptionTitle = TEXT("DESTROY THE EARTH FORTRESS");
		CaptionBody = TEXT("Destroy the fortress, the outpost and every last reserve ship.");
		SetOverheadCamera(BaseLocation + FVector(10000.f, -4000.f, 0.f), 62000.f);
		return;
	}
	FinishIntroIntoCombat();
}

void AMissionOneDirector::UpdateM11Intro(float Dt)
{
	PhaseTime += Dt;
	if (!bFlagA && PhaseTime >= 0.3f)
	{
		bFlagA = true;
		ClearAllShips();
		SetupMissionCombat(11, false);
	}
	if (PhaseTime < 5.2f)
	{
		CaptionTitle = MissionTitle;
		CaptionBody = TEXT("Proxima Rift  ·  The Terran Empire rallies its largest combined armada.");
		SetOverheadCamera(FVector(52000.f * FSpaceGameConfig::Get().LateMissionSpawnScale, 0.f, 0.f), 78000.f);
		return;
	}
	if (PhaseTime < 10.4f)
	{
		CaptionTitle = TEXT("GRAND FLEET CLASH");
		CaptionBody = TEXT("All Katuri carriers and battleships advancing — shatter all three enemy armadas!");
		SetOverheadCamera(BaseLocation + FVector(12000.f, 0.f, 0.f), 74000.f);
		return;
	}
	FinishIntroIntoCombat();
}

void AMissionOneDirector::UpdateM12Intro(float Dt)
{
	PhaseTime += Dt;
	if (!bFlagA && PhaseTime >= 0.3f)
	{
		bFlagA = true;
		ClearAllShips();
		SetupMissionCombat(12, false);
	}
	const float LateScale = FSpaceGameConfig::Get().LateMissionSpawnScale;
	if (PhaseTime < 5.4f)
	{
		CaptionTitle = MissionTitle;
		CaptionBody = TEXT("Apocalypse Outpost  ·  Twin starbases and the last Terran grand fleet.");
		SetOverheadCamera(FVector(48000.f * LateScale, 16000.f * LateScale, 0.f), 82000.f);
		return;
	}
	if (PhaseTime < 10.8f)
	{
		CaptionTitle = TEXT("TOTAL WAR");
		CaptionBody = TEXT("Destroy both Apocalypse Fortresses, all three outposts and every reserve ship!");
		SetOverheadCamera(BaseLocation + FVector(12000.f, 4000.f, 0.f), 74000.f);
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
	CaptionBody = TEXT("Press SPACE for Mission 11: Crimson Armada  ·  R Replay  ·  M Missions");
	SetOverheadCamera(EarthFocus, 76000.f);
}

void AMissionOneDirector::UpdateCombat(float Dt)
{
	WaveTime += Dt;
	MissionElapsedSec += Dt;
	UpdateAce();
	UpdateElites(Dt);
	UpdateBonusGoal(Dt);
	UpdateBossAttacks(Dt);

	if (CurrentMission == 1 || CurrentMission == 2 || CurrentMission == 4 || CurrentMission == 5 || CurrentMission == 6)
	{
		UpdateTrickleSpawner(Dt);
	}

	if (CurrentMission >= 13) return UpdateLateMission(Dt);
	RunTimeline();
	UpdateSecondAct(Dt);

	const int32 AliveAllies = GetAliveAlliesCount();
	const int32 Hostiles = GetAliveHostilesCount();
	const int32 PendingHostiles = PendingArrivals.Num();

	if (CurrentMission == 2)
	{
		// Close the gap before the rearguard leaves the gate.
		DispatchTimer -= Dt;
		if (DispatchTimer <= 0.f && DispatchedCount < AlliedShips.Num())
		{
			int32 DispatchedThisTick = 0;
			while (DispatchedThisTick < 2 && DispatchedCount < AlliedShips.Num())
			{
				if (AAIShip* Ally = AlliedShips[DispatchedCount].Get())
				{
					if (!Ally->bDestroyed && !Ally->bEscaped)
					{
						Ally->Behavior = EAIBehavior::EscortToJump;
						DispatchedThisTick++;
					}
				}
				DispatchedCount++;
			}
			DispatchTimer = DispatchedCount + 2 >= AlliedShips.Num() ? 3.1f : 6.2f;
		}
		// Let evacuating allies sprint to the jump gate whenever no hostile threatens their lane.
		const UCombatRegistrySubsystem* Reg = UCombatRegistrySubsystem::Get(GetWorld());
		for (const auto& Ptr : AlliedShips)
		{
			AAIShip* Ally = Ptr.Get();
			if (!Ally || Ally->bDestroyed || Ally->bEscaped || Ally->Behavior != EAIBehavior::EscortToJump) continue;
			bool bThreatNear = false;
			if (Reg)
			{
				const FVector ALoc = Ally->GetActorLocation();
				for (const TWeakObjectPtr<AAIShip>& HPtr : Reg->GetEnemies(EShipFaction::Katuri))
				{
					const AAIShip* H = HPtr.Get();
					if (H && !H->bDestroyed && !H->bEscaped && !H->bCutsceneShip &&
					    FVector::DistSquared2D(ALoc, H->GetActorLocation()) < FMath::Square(28000.f))
					{
						bThreatNear = true;
						break;
					}
				}
			}
			Ally->bClearToJump = !bThreatNear;
		}
		if (AliveAllies + EscapedAllies <= 0)
		{
			EnterEndPhase(EMissionPhase::Defeat, TEXT("OBJECTIVES FAILED"), TEXT("All allied ships were lost. Press R to Retry."));
			return;
		}
		if (AliveAllies == 0 && EscapedAllies > 0 && !bAllEscapedNotice)
		{
			bAllEscapedNotice = true;
			bTrickleActive = false;
			bTrickleFinished = true;
			PendingArrivals.Reset();
			CaptionTitle = TEXT("ALL SHIPS HAVE MADE THE JUMP");
			CaptionBody = TEXT("Destroy all remaining enemies!");
			ObjectiveText = TEXT("Destroy remaining Terran raiders");
		}
		if (bAllEscapedNotice && Hostiles <= 0 && PendingHostiles <= 0)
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
		if (bTrickleFinished && Hostiles <= 0 && PendingHostiles <= 0)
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
		if (!bOutpostAlive)
		{
			// Once the Outpost falls, any regrouping Terran groups switch immediately to full combat.
			for (const auto& Ptr : HostileShips)
			{
				if (AAIShip* H = Ptr.Get(); H && !H->bDestroyed && (H->Behavior == EAIBehavior::RegroupAtOutpost || H->Behavior == EAIBehavior::Patrol))
				{
					H->PatrolWaypoints.Reset();
					H->Behavior = EAIBehavior::Combat;
				}
			}
		}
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

	if (CurrentMission == 5 || CurrentMission == 6)
	{
		if (CurrentMission == 6 && !GetBossOutpost())
		{
			EnterEndPhase(EMissionPhase::Defeat, TEXT("TARYMAR LOST"), TEXT("Both orbital Citadels have fallen."));
			return;
		}
		if (bTrickleFinished && Hostiles <= 0 && PendingHostiles <= 0)
		{
			if (CurrentMission == 5)
				EnterEndPhase(EMissionPhase::Victory, TEXT("ALL CLEAR  —  SIEGE LINES BROKEN"),
				              TEXT("Press SPACE for Mission 6: Desperate Times (or R to Replay)."));
			else
				EnterEndPhase(EMissionPhase::Victory, TEXT("ALL CLEAR  —  TARYMAR SAVED"),
				              TEXT("Press SPACE for Mission 7: Starbase 69 (or R to Replay)."));
		}
		return;
	}

	if (CurrentMission == 8)
	{
		if (Phase == EMissionPhase::CombatWave1 && (Hostiles <= 2 || WaveTime >= 44.f)) StartM8Wave(2);
		else if (Phase == EMissionPhase::CombatWave2 && (Hostiles <= 2 || WaveTime >= 48.f)) StartM8Wave(3);
		else if (Phase == EMissionPhase::CombatWave3 && Hostiles <= 0)
		{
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
			return;
		}
		if (Hostiles <= 0 && AliveSt == 0)
		{
			EnterEndPhase(EMissionPhase::Victory, TEXT("ALL CLEAR  —  MARS HAS FALLEN"),
			              TEXT("Press SPACE for Mission 10: Apocalypse Now (or R to Replay)."));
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
			return;
		}
		if (Hostiles <= 0 && AliveSt == 0)
		{
			bFinaleActive = true;
			bFlagA = bFlagB = false;
			FinaleExplosionTimer = 0.4f;
			EnterEndPhase(EMissionPhase::Victory, TEXT("APOCALYPSE NOW  —  EARTH IS DEFENSELESS"),
			              TEXT("Press SPACE for Mission 11: Crimson Armada (or R to Replay)."));
		}
		return;
	}

	if (CurrentMission == 11)
	{
		if (Phase == EMissionPhase::CombatWave1 && (Hostiles <= 7 || WaveTime >= 42.f)) StartM11Wave(2);
		else if (Phase == EMissionPhase::CombatWave2 && (Hostiles <= 6 || WaveTime >= 46.f)) StartM11Wave(3);
		else if (Phase == EMissionPhase::CombatWave3 && Hostiles <= 0)
		{
			EnterEndPhase(EMissionPhase::Victory, TEXT("ALL CLEAR  —  CRIMSON ARMADA SHATTERED"),
			              TEXT("Press SPACE for Mission 12: Apocalypse Outpost (or R to Replay)."));
		}
		return;
	}

	if (CurrentMission == 12)
	{
		int32 AliveSt = 0, TotalSt = 0;
		float Pct = 0.f;
		FString Label;
		GetObjectiveStationSummary(AliveSt, TotalSt, Pct, Label);
		if (Phase == EMissionPhase::CombatWave1 && (AliveSt <= 3 || Hostiles <= 10 || WaveTime >= 42.f))
		{
			StartM12Reinforcements(2);
			return;
		}
		if (Phase == EMissionPhase::CombatWave2 && (AliveSt <= 1 || Hostiles <= 8 || WaveTime >= 46.f))
		{
			StartM12Reinforcements(3);
			return;
		}
		if (Phase == EMissionPhase::CombatWave3 && Hostiles <= 0 && AliveSt == 0)
		{
			EnterEndPhase(EMissionPhase::Victory, TEXT("APOCALYPSE OUTPOST DESTROYED  —  VICTORY"),
			              TEXT("Distress calls are coming in from the survivors. Press SPACE for Mission 13: No One Left Behind."));
		}
		return;
	}

	// Mission 1: trickle spawner runs through Stages 1-3, then victory once remaining hostiles are cleared.
	if (bTrickleFinished && Hostiles <= 0 && PendingHostiles <= 0)
	{
		EnterEndPhase(EMissionPhase::Victory, TEXT("ALL CLEAR  —  SIRIUS PRIME HOLDS"),
		              TEXT("Press SPACE for Mission 2: The Gathering (or R to Replay)."));
	}
}

void AMissionOneDirector::EnterEndPhase(EMissionPhase EndPhase, const FString& Title, const FString& Body)
{
	Floats.Reset();
	Chain = 0;
	bTrickleActive = false;
	PendingArrivals.Reset();
	for (TActorIterator<AAIShip> It(GetWorld()); It; ++It) if (!It->bDestroyed) It->SetActorTickEnabled(false);
	for (TActorIterator<AFighterProjectile> It(GetWorld()); It; ++It) It->Destroy();
	if (EndPhase == EMissionPhase::Victory && CurrentMission < MissionMenu::Count)
	{
		SaveFleet();
		bHasAmmoSnapshot = false; // Carry newly earned ammo forward into the next mission.
	}
	Phase = EndPhase;
	PhaseTime = 0.f;
	if (auto* Radio = GetWorld()->GetSubsystem<UCommsSubsystem>()) Radio->Clear();
	if (EndPhase == EMissionPhase::Victory) Story(TEXT("Win"), 1.1f);
	else UCommsSubsystem::Say(GetWorld(), TEXT("Any_Defeat"), 1.3f);
	CaptionTitle = Title;
	CaptionBody = Body;
	TMap<FName,int32> Roster;
    for (FName Key : JumpedHulls) Roster.FindOrAdd(Key)++;
    int32 Saved = JumpedHulls.Num();
    float ProtectedHP = 0, ProtectedMax = 0;
    for (const auto& Ref : AlliedShips)
    {
        if (!Ref.IsValid() || Ref->bDestroyed || Ref->bEscaped) continue;
        if (Ref->IsStationary())
        {
            ProtectedHP += Ref->CurrentHull + Ref->CurrentShield;
            ProtectedMax += Ref->MaxHull + Ref->MaxShield;
        }
        else if (!Ref->bIsCarrierCraft)
        {
            Roster.FindOrAdd(Ref->ShipKey)++;
            ++Saved;
        }
    }
    for (FName Key : Reserve) Roster.FindOrAdd(Key)++;
    Saved += Reserve.Num();
    TArray<FString> Parts;
    for (const auto& Entry : Roster)
    {
        FString Name = Entry.Key.ToString();
        Parts.Add(FString::Printf(TEXT("%d× %s"),Entry.Value,*Name.ToUpper()));
    }
    DebriefFleet = FString::Printf(TEXT("SURVIVING FLEET   %d     /     %s"), Saved, *FString::Join(Parts,TEXT("    ")));
    const float Survival = FMath::Clamp(float(GetAliveAlliesCount()+EscapedAllies)/FMath::Max(1,InitialAllies),0.f,1.f);
    float Objective = ProtectedMax > 0 ? ProtectedHP/ProtectedMax : 1.f;
    if (CurrentMission == 7) Objective *= 1.f-float(SuppliesLost)/FMath::Max(1,SuppliesTotal);
    if (CurrentMission >= 13) Objective = GoalGrade();
    if (CurrentMission == 4) Objective = float(TransportsDestroyed)/FMath::Max(1,TransportsDestroyed+TransportsEscaped);
    const float Pace = FMath::Clamp(1.f-MissionElapsedSec/(CurrentMission >= 11 ? 300.f : 180.f),0.f,1.f);
    const float Bonus = CloseBonusGoal(EndPhase == EMissionPhase::Victory) ? .07f : 0.f;
    const float Grade = .45f*Survival+.35f*Objective+.20f*Pace+Bonus;
    MissionGrade = EndPhase == EMissionPhase::Defeat ? TEXT("C") : Grade >= .86f ? TEXT("S") :
        Grade >= .72f ? TEXT("A") : Grade >= .55f ? TEXT("B") : TEXT("C");
    if (EndPhase == EMissionPhase::Victory) RecordGrade();
    CloseCareerBattle(EndPhase == EMissionPhase::Victory, Bonus > 0.f);
    ObjectiveText = EndPhase == EMissionPhase::Victory ? TEXT("Mission Complete") : TEXT("Mission Failed");
	if (AFighterPawn* Player = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0)))
	{
		Player->SetCutsceneControl(true);
	}
	if (APlayerController* PC = GetWorld()->GetFirstPlayerController())
	{
		if (CutsceneCamera) PC->SetViewTargetWithBlend(CutsceneCamera, 0.8f);
	}
	if (!bSelfReviewMode) UBattleAudio::PlayLocal(GetWorld(), EndPhase == EMissionPhase::Victory ? TEXT("Victory") : TEXT("Defeat"), 0.36f);
}

void AMissionOneDirector::UpdateEndOrbit(float Dt)
{
	PhaseTime += Dt;
	const FVector Focus = UGameplayStatics::GetPlayerPawn(GetWorld(), 0)
		? UGameplayStatics::GetPlayerPawn(GetWorld(), 0)->GetActorLocation()
		: BaseLocation;
	if (Phase != EMissionPhase::Victory || !CutsceneCamera) return SetOverheadCamera(Focus, 24000.f);

	// A slow pass around the pilot's ship. Each mission uses the next of three moves.
	const float A = 1.f - FMath::Exp(-PhaseTime / 9.f);
	const float Heading = UGameplayStatics::GetPlayerPawn(GetWorld(), 0)->GetActorRotation().Yaw;
	float Turn, Out, Up;
	switch (CurrentMission % 3)
	{
	case 0:  Turn = FMath::Lerp(150.f, 35.f, A);  Out = FMath::Lerp(7200.f, 5200.f, A); Up = FMath::Lerp(3600.f, 1500.f, A); break; // Round to the bow.
	case 1:  Turn = FMath::Lerp(-30.f, -62.f, A); Out = FMath::Lerp(4200.f, 9800.f, A); Up = FMath::Lerp(900.f, 4200.f, A);  break; // Pull back to show the fleet.
	default: Turn = FMath::Lerp(-160.f, -75.f, A); Out = FMath::Lerp(9000.f, 5600.f, A); Up = FMath::Lerp(1200.f, 2300.f, A); break; // Along the port side.
	}
	FVector Eye = Focus + FRotator(0.f, Heading + Turn, 0.f).Vector() * Out + FVector(0.f, 0.f, Up);
	// Rise over any hull in the way.
	for (TActorIterator<AAIShip> It(GetWorld()); It; ++It)
	{
		const FVector Half = It->GetHullHalfExtents();
		const float Room = Half.Size2D() + 900.f;
		const float Gap = FVector::Dist2D(Eye, It->GetActorLocation());
		const float Lift = It->GetActorLocation().Z + Half.Z + 900.f;
		if (!It->bDestroyed && Gap < Room * 1.5f) Eye.Z = FMath::Max(Eye.Z, FMath::Lerp(Lift, Up, FMath::SmoothStep(Room, Room * 1.5f, Gap)));
	}
	// Look below the ship, so that the cards at the bottom do not cover it.
	const FVector At = Focus - FVector(0.f, 0.f, Out * .13f);
	CutsceneCamera->SetActorLocationAndRotation(Eye, (At - Eye).Rotation());
}

void AMissionOneDirector::NotifyShipDestroyed(AAIShip* Ship)
{
	if (!Ship || Ship->bCutsceneShip) return;
	if (Factions::IsFoe(Ship->Faction))
	{
		Kills++;
		if (Ship->bAce) Story(TEXT("AceDown"), .3f);
		const float Now = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.f;
		const bool bCapital = Ship->bIsCarrier || Ship->IsStationary() || Ship->GetShipLengthCm() > 6000.f;
		if (bCapital)
		{
			UBattleAudio::Sting(GetWorld(), TEXT("StingCapital"));
			UCommsSubsystem::Chatter(GetWorld(), {TEXT("Any_Capital"), TEXT("Any_CapitalB"), TEXT("Any_CapitalC")}, 40.f);
		}
		const bool bPlayerCredit = Ship->WasCreditedToPlayer(Now);
		ScoreBonusKill(Ship, bPlayerCredit);
		if (bPlayerCredit)
		{
			PlayerKills++;
			++LoadRecord()->Destroyed.FindOrAdd(Ship->ShipKey);
			if (Ship->bAce) ++LoadRecord()->AceWins;
			// Kills within a few seconds of each other build a multiplier.
			Chain = Now < ChainUntil ? Chain + 1 : 1;
			ChainUntil = Now + ChainSeconds;
			BestChain = FMath::Max(BestChain, Chain);
			const int32 Points = FMath::RoundToInt((Ship->MaxShield + Ship->MaxHull) * 2.5f * GetChainMultiplier());
			Score += Points;
			AddFloat(Ship->GetActorLocation(), Chain > 1 ? FString::Printf(TEXT("+%d   x%.2g"), Points, GetChainMultiplier())
			                                            : FString::Printf(TEXT("+%d"), Points), FLinearColor(1.f, .62f, .1f));
			if (Chain > 1) UBattleAudio::PlayLocal(GetWorld(), TEXT("Chain"), .26f, .05f, FMath::Pow(2.f, FMath::Min(Chain - 2, 7) / 12.f));
		}
		else
		{
			Score += FMath::RoundToInt((Ship->MaxShield + Ship->MaxHull) * 0.5f);
		}
		if (Ship->bIsTransport) TransportsDestroyed++;
		if (bPlayerCredit && Ship->Elite != EElite::None) RewardElite(*Ship);
		TryDropPowerup(Ship);
	}
	else
	{
		ScoreBonusKill(Ship, false);
		if (Ship->bIsTransport) SuppliesLost++;
	}
}

FVector AMissionOneDirector::ObjectiveCentre() const
{
	const AActor* Pilot = UGameplayStatics::GetPlayerPawn(GetWorld(), 0);
	return Pilot ? Pilot->GetActorLocation() * FVector(1, 1, 0) : FVector::ZeroVector;
}

void AMissionOneDirector::Story(const TCHAR* Moment, float Delay) const
{
	// The modes have names, because their numbers move when the campaign grows.
	const FString Chapter = CurrentMission == MissionMenu::Endless ? FString(TEXT("Night")) : CurrentMission == MissionMenu::School ? FString(TEXT("School")) :
		CurrentMission == MissionMenu::Custom ? FString(TEXT("Battle")) : FString::Printf(TEXT("M%02d"), CurrentMission);
	UCommsSubsystem::Say(GetWorld(), Chapter + TEXT("_") + Moment, Delay);
}

void AMissionOneDirector::NotifyPartBroken(const AAIShip* Ship, const FShipPart& Part, bool bPilot)
{
	if (!Factions::IsFoe(Ship->Faction) || !bPilot) return;
	constexpr int32 Points = 150;
	++LoadRecord()->PartsBroken;
	Score += Points;
	const TCHAR* Name = Part.Kind == EShipPart::Gun ? TEXT("BATTERY") : Part.Kind == EShipPart::Drive ? TEXT("DRIVE") : TEXT("LAUNCH BAY");
	AddFloat(Ship->PartLocation(Part), FString::Printf(TEXT("%s DESTROYED  +%d"), Name, Points), FLinearColor(1.f, .42f, .12f));
	UBattleAudio::PlayLocal(GetWorld(), TEXT("KillConfirm"), .30f, .1f, .8f);
}

void AMissionOneDirector::AddFloat(const FVector& Where, const FString& Text, FLinearColor Hue)
{
	const float Now = GetWorld()->GetTimeSeconds();
	Floats.RemoveAll([Now](const FFloatText& F) { return Now - F.Born > FFloatText::Life; });
	if (Floats.Num() >= 12) Floats.RemoveAt(0);
	Floats.Add({Where, Text, Hue, Now});
}

float AMissionOneDirector::GetChainFraction() const
{
	return Chain > 1 ? FMath::Clamp((ChainUntil - GetWorld()->GetTimeSeconds()) / ChainSeconds, 0.f, 1.f) : 0.f;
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
	if (CurrentMission >= 13) OnTransportDocked(Ship);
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
	if (CurrentMission == MissionMenu::Endless) return EndEndless();
	if (CurrentMission == MissionMenu::School) return RetrySchool();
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
	return BossOutpost.IsValid() && !BossOutpost->bDestroyed ? BossOutpost.Get() : nullptr;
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
	}
	const float FormLimit = FlightCombat::GetFormationAltitude();
	for (TActorIterator<AAIShip> It(GetWorld()); It; ++It)
	{
		if (!It->bDestroyed && !It->bEscaped)
		{
			ReviewAltitudeExcessCm = FMath::Max(ReviewAltitudeExcessCm, FMath::Abs(static_cast<float>(It->GetActorLocation().Z)) - FormLimit);
		}
	}

	float PlayerPxSize = 0.f;
	float PilotAltitudeCm = 0.f;
	if (AFighterPawn* Player = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0)))
	{
		PilotAltitudeCm = Player->GetActorLocation().Z;
		ReviewAltitudeExcessCm = FMath::Max(ReviewAltitudeExcessCm, FMath::Abs(PilotAltitudeCm) - FlightCombat::GetPilotAltitude());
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
		TEXT("{\"file\":\"%s\",\"camera\":\"%s\",\"mission\":%d,\"alive_allies\":%d,\"alive_hostiles\":%d,\"projectiles\":%d,\"player_px_size\":%.2f,\"altitude_cm\":%.1f}"),
		*Filename, *CameraLabel, CurrentMission, GetAliveAlliesCount(), GetAliveHostilesCount(), ProjCount, PlayerPxSize, PilotAltitudeCm);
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
		TEXT("M_PlanetClouds"),
		TEXT("M_SaturnRings"),
		TEXT("M_Moon"), TEXT("M_Asteroid"),
		TEXT("M_StarPoint"),
		TEXT("M_PlanetAtmosphere"),
		TEXT("M_NebulaCloud"),
		TEXT("M_StarCorona"),
		TEXT("M_PlasmaBolt"),
		TEXT("M_Missile"),
		TEXT("M_Pickup"),
		TEXT("M_RangeBeacon"),
		TEXT("M_EnergyOrb"),
		TEXT("M_EnginePlume"),
		TEXT("M_WarpPortal"),
		TEXT("M_ExplosionCore"),
		TEXT("M_ShockwaveRing"),
		TEXT("M_ShieldHit"),
		TEXT("M_ShieldSkin"),
		TEXT("M_WreckHull"),
		TEXT("M_FleetHull"),
		TEXT("M_CapitalHull_Master"),
	};
	TArray<FString> MatEntries;
	for (const FString& Name : MatNames)
	{
		const FString Path = FString::Printf(TEXT("/Game/Materials/%s.%s"), *Name, *Name);
		const bool bLoaded = LoadObject<UMaterialInterface>(nullptr, *Path) != nullptr;
		MatEntries.Add(FString::Printf(TEXT("\"%s\":%s"), *Name, bLoaded ? TEXT("true") : TEXT("false")));
	}

	const FString Json = FString::Printf(
		TEXT("{\n  \"avg_fps\": %.2f,\n  \"avg_frame_ms\": %.2f,\n  \"viewport_w\": %d,\n  \"viewport_h\": %d,\n  \"altitude_excess_cm\": %.3f,\n  \"auto_return_to_plane\": %s,\n  \"cutscene_phase_bug_check\": %s,\n  \"materials_loaded\": {%s},\n  \"shots\": [\n    %s\n  ]\n}\n"),
		AvgFps, AvgFrameMs, VPW, VPH, ReviewAltitudeExcessCm,
        FSpaceGameConfig::Get().bAutoReturnToPlane ? TEXT("true") : TEXT("false"),
		bCutscenePhaseBugDetected ? TEXT("true") : TEXT("false"),
		*FString::Join(MatEntries, TEXT(", ")),
		*FString::Join(ReviewShotJsonEntries, TEXT(",\n    ")));

	const FString OutPath = ReviewOutDir / TEXT("telemetry.json");
	FFileHelper::SaveStringToFile(Json, *OutPath, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
	UE_LOG(LogTemp, Display, TEXT("SelfReview wrote telemetry to %s"), *OutPath);
}

void AMissionOneDirector::FinishSelfReview()
{
	if (bRecordingMix)
	{
		bRecordingMix = false;
		UAudioMixerBlueprintLibrary::StopRecordingOutputToAnyPath(
			this, EAudioRecordingExportType::WavFile, TEXT("combat"), ReviewOutDir);
		// The mixer writes the file asynchronously.
		ReviewFramesLeft = 30;
		return;
	}
	if (ReviewFramesLeft > 0) { --ReviewFramesLeft; return; }
	WriteReviewTelemetry();
	bSelfReviewMode = false;
	FPlatformMisc::RequestExit(false);
}

void AMissionOneDirector::UpdateSelfReview(float Dt)
{
	if (ReviewSuite == TEXT("fleet"))
	{
		UpdateFleetReview(Dt);
		return;
	}
	if (ReviewSuite == TEXT("instruments"))
	{
		UpdateInstrumentReview(Dt);
		return;
	}
	if (ReviewSuite == TEXT("effects"))
	{
		UpdateEffectsReview(Dt);
		return;
	}
	if (ReviewSuite == TEXT("projectiles"))
	{
		UpdateProjectileReview(Dt);
		return;
	}
	if (ReviewSuite == TEXT("parts"))
	{
		UpdatePartsReview(Dt);
		return;
	}
	if (ReviewSuite == TEXT("comms"))
	{
		UpdateCommsReview(Dt);
		return;
	}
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
		FinishSelfReview();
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

	static const TCHAR* ShotNames[] = {
		TEXT("01_m4_transport_alley.png"),
		TEXT("02_m5_siege_lines.png"),
		TEXT("03_m6_desperate_times.png"),
		TEXT("04_m7_starbase_69.png"),
		TEXT("05_m8_carrier_battle.png"),
		TEXT("06_m9_god_of_war.png"),
		TEXT("07_m10_apocalypse_now.png"),
		TEXT("08_starbases_closeup.png"),
        TEXT("09_m11_armada.png"),
        TEXT("10_m12_fortresses.png"),
        TEXT("11_m13_rescue.png"),
        TEXT("12_m14_beacons.png"),
        TEXT("13_m15_sovereign.png"),
        TEXT("14_m16_last_light.png"),
        TEXT("15_m17_passage.png"),
        TEXT("16_m18_crown.png"),
        TEXT("17_m19_garden.png"),
        TEXT("18_m20_hollow.png"),
        TEXT("19_m21_four_fleets.png"),
	};
	static const TCHAR* ShotCameras[] = {
		TEXT("Tactical25D"),
		TEXT("Tactical25D"),
		TEXT("Tactical25D"),
		TEXT("Tactical25D"),
		TEXT("Tactical25D"),
		TEXT("Tactical25D"),
		TEXT("Tactical25D"),
		TEXT("HeroCloseup"),
        TEXT("Tactical25D"), TEXT("Tactical25D"),
        TEXT("Tactical25D"), TEXT("Tactical25D"), TEXT("Tactical25D"), TEXT("Tactical25D"), TEXT("Tactical25D"),
        TEXT("Tactical25D"), TEXT("Tactical25D"), TEXT("Tactical25D"), TEXT("Tactical25D"),
    };
    static_assert(UE_ARRAY_COUNT(ShotNames) == UE_ARRAY_COUNT(ShotCameras));

    if (ReviewStep >= UE_ARRAY_COUNT(ShotNames))
	{
		FinishSelfReview();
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
			const FVector TerranOffset(14000.f, 12000.f, 0.f);
			if (Player)
			{
				Player->SetCameraStyle(ECameraStyle::Tactical25D);
				Player->ResetFlightState(FTransform(FRotator(0.f, 20.f, 0.f), FVector(8000.f, 12000.f, 0.f) + TerranOffset));
				Player->SetCutsceneControl(false);
				Player->HullMesh->SetVisibility(true, true);
				if (PC) PC->SetViewTargetWithBlend(Player, 0.f);
			}
			const TArray<FVector> AllyPos = {
				FVector(-4000.f,  4000.f, 0.f) + TerranOffset, FVector(-2000.f, 12500.f, 0.f) + TerranOffset,
				FVector( 2000.f,  6000.f, 0.f) + TerranOffset, FVector( 4000.f, 15000.f, 0.f) + TerranOffset,
				FVector( 2500.f,   500.f, 0.f) + TerranOffset, FVector( 4000.f,  9500.f, 0.f) + TerranOffset,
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
			ASpaceEffectActor::SpawnExplosion(GetWorld(), FVector(19000.f, 9500.f, 0.f) + TerranOffset, 3.2f);
			if (Player) { Player->LockNearestHostile(); Player->TriggerReviewSalvo(); }
			ReviewFramesLeft = 24;
		}
		else if (ReviewStep == 6) // M10 Apocalypse Now (Earth + Moon + Fortress framed cleanly)
		{
			StartMission(10);
			SkipIntro();
			const FVector TerranOffset(16000.f, -10000.f, 0.f);
			if (Player)
			{
				Player->SetCameraStyle(ECameraStyle::Tactical25D);
				Player->ResetFlightState(FTransform(FRotator(0.f, -15.f, 0.f), FVector(5000.f, -4000.f, 0.f) + TerranOffset));
				Player->SetCutsceneControl(false);
				Player->HullMesh->SetVisibility(true, true);
				if (PC) PC->SetViewTargetWithBlend(Player, 0.f);
			}
			const TArray<FVector> ArmadaPos = {
				FVector(-10000.f,  7000.f, 0.f) + TerranOffset, FVector(-8500.f, -6500.f, 0.f) + TerranOffset,
				FVector( -4500.f,  2500.f, 0.f) + TerranOffset, FVector(-4000.f, -9500.f, 0.f) + TerranOffset,
				FVector(   500.f,  7500.f, 0.f) + TerranOffset, FVector(  500.f, -1500.f, 0.f) + TerranOffset,
				FVector(  1000.f, -8500.f, 0.f) + TerranOffset, FVector(-1500.f,  6000.f, 0.f) + TerranOffset,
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
			ASpaceEffectActor::SpawnExplosion(GetWorld(), FVector(21000.f, -6000.f, 0.f) + TerranOffset, 3.8f);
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
		else
        {
            // Reproduce a late campaign's veteran fleet without reading the user's saves.
            const int32 Mission = ReviewStep + 3;
            auto& Fleet = Checkpoints.FindOrAdd(Mission);
            Fleet.Reset();
            for (int32 Rank = 0; Rank < 5; ++Rank)
            {
                Fleet.Append({TEXT("mite"), TEXT("scarab"), TEXT("sickle"), TEXT("manta"),
                              TEXT("talon"), TEXT("nautilus"), TEXT("scarab"), TEXT("mite")});
            }
            StartMission(Mission);
            SkipIntro();
            if (Player)
            {
                Player->SetCameraStyle(ECameraStyle::Tactical25D);
                Player->SetTacticalZoomScale(2.f);
                // Show what each late mission is about: a stranded ship, a ring, the flagship, a pylon.
                const TMap<int32, FVector> Spots = {{13, {2000,-38000,0}}, {14, {-22000,-38000,0}}, {15, {-4000,2000,0}}, {17, {-34000,-4000,0}}, {18, {-12000,-36000,0}},
                    {19, {36000,8000,0}}, {20, {8000,-26000,0}}, {21, {18000,-34000,0}}};
                if (const FVector* Spot = Spots.Find(Mission)) Player->ResetFlightState(FTransform(FRotator::ZeroRotator, *Spot));
                if (PC) PC->SetViewTargetWithBlend(Player,0.f);
            }
            ArmadaReviewFrames = 0;
            ReviewFramesLeft = 9;
        }
        ReviewStage = 1;
		return;
	}

	if (ReviewStage == 1)
	{
        if (ReviewStep >= 8)
        {
            // Nobody flies the ship in this capture, so keep it alive.
            if (auto* Pilot = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0))) Pilot->CurrentHull = Pilot->MaxHull;
            UpdateCombat(Dt);
            ++ArmadaReviewFrames;
            // Allow time for the first bay launches at any rendering frame rate.
            if (MissionElapsedSec < 9.f) return;
            if (ReviewFramesLeft == 9)
            {
                UE_LOG(LogTemp, Display, TEXT("Armada review M%d: %d ships, %.2f ms/frame over %d frames"),
                    CurrentMission, GetAliveAlliesCount() + GetAliveHostilesCount(),
                    MissionElapsedSec * 1000.f / ArmadaReviewFrames, ArmadaReviewFrames);
            }
        }
        if (ReviewStep != 7 && ReviewFramesLeft == 8)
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
		if (bCaptureFrames && bSelfReviewMode && (bRecordingMix || !FParse::Param(FCommandLine::Get(), TEXT("CaptureMix"))))
		{
			const FString FramePath = ReviewOutDir / FString::Printf(TEXT("frame_%05d.png"), CaptureFrameIndex++);
			FScreenshotRequest::RequestScreenshot(FramePath, ReviewSuite != TEXT("effects") && ReviewSuite != TEXT("projectiles"), false);
		}
		return;
	}

	if (APlayerController* PC = GetWorld()->GetFirstPlayerController())
	{
		USpaceMenuSubsystem* Menu = USpaceMenuSubsystem::Get(GetWorld());
		if (MissionSelection)
		{
			const int32 Before = MissionSelection;
			const int32 Level = static_cast<int32>(FSpaceGameConfig::Get().Difficulty);
			UpdateMissionMenu(*PC);
			if (MissionSelection && MissionSelection != Before) UBattleAudio::PlayLocal(GetWorld(), TEXT("UIMove"), .30f);
			else if (!MissionSelection) UBattleAudio::PlayLocal(GetWorld(), bLaunched ? TEXT("MissionStart") : TEXT("UIBack"), .34f);
			else if (Level != static_cast<int32>(FSpaceGameConfig::Get().Difficulty)) UBattleAudio::PlayLocal(GetWorld(), TEXT("UITick"), .34f);
			bLaunched = false;
			if (Menu) Menu->SuppressToggleThisFrame();
			return;
		}
		if (UGameplayStatics::IsGamePaused(GetWorld()))
		{
			if ((!Menu || Menu->GetActiveTab() == EPauseMenuTab::Main) &&
			    (Menu ? Menu->WasActionPressed(*PC, EFlightAction::MissionMenu) : PC->WasInputKeyJustPressed(EKeys::M)))
			{
				OpenMissionMenu();
				if (Menu) Menu->SuppressToggleThisFrame();
			}
			return;
		}
		if (Menu ? Menu->WasActionPressed(*PC, EFlightAction::MissionMenu) : PC->WasInputKeyJustPressed(EKeys::M))
		{
			OpenMissionMenu();
			if (Menu) Menu->SuppressToggleThisFrame();
			return;
		}
		if (IsInterlude() && (PC->WasInputKeyJustPressed(EKeys::SpaceBar) || Gamepad::Pressed(*PC, EKeys::Enter)))
		{
			EndInterlude();
			return;
		}
		if (Phase == EMissionPhase::IntroCutscene &&
			(PC->WasInputKeyJustPressed(EKeys::SpaceBar) || Gamepad::Pressed(*PC, EKeys::Enter)))
		{
			SkipIntro();
			return;
		}
		if (Phase == EMissionPhase::Victory && IsEpilogue() &&
			(PC->WasInputKeyJustPressed(EKeys::SpaceBar) || Gamepad::Pressed(*PC, EKeys::Enter)))
		{
			EndEpilogue();
			return;
		}
		if (Phase == EMissionPhase::Victory) UpdateRefitChoice(*PC);
		if (Phase == EMissionPhase::Victory &&
			(PC->WasInputKeyJustPressed(EKeys::SpaceBar) || Gamepad::Pressed(*PC, EKeys::Enter)))
		{
			if (CurrentMission < MissionMenu::Count)
			{
				StartMission(CurrentMission + 1);
				StartInterlude();
			}
			else OpenMissionMenu();
			return;
		}
		if ((Phase == EMissionPhase::Victory || Phase == EMissionPhase::Defeat) &&
			Gamepad::Pressed(*PC, EKeys::R))
		{
			RestartMission();
			return;
		}
	}

	if (IsInterlude()) return UpdateInterlude(Dt);
	if (Phase != StoryPhase)
	{
		StoryPhase = Phase;
		if (Phase == EMissionPhase::CombatWave1) Story(TEXT("Wave1"), .6f);
		if (Phase == EMissionPhase::CombatWave2) Story(TEXT("Wave2"), .6f);
		if (Phase == EMissionPhase::CombatWave3) Story(TEXT("Wave3"), .6f);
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
		case 10: UpdateM10Intro(Dt); break;
		case 11: UpdateM11Intro(Dt); break;
		case 12: UpdateM12Intro(Dt); break;
		default: UpdateLateIntro(Dt); break;
		}
		break;
	case EMissionPhase::CombatWave1:
	case EMissionPhase::CombatWave2:
	case EMissionPhase::CombatWave3:
		UpdateCombat(Dt);
		break;
	case EMissionPhase::Victory:
		if (bFinaleActive) UpdateM10Finale(Dt);
		else if (IsEpilogue()) UpdateEpilogue(Dt);
		else UpdateEndOrbit(Dt);
		break;
	case EMissionPhase::Defeat:
		UpdateEndOrbit(Dt);
		break;
	}
}

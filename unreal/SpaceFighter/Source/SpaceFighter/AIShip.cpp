#include "AIShip.h"
#include "CombatRegistry.h"
#include "FlightCombat.h"
#include "GameConfig.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/DamageEvents.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "FighterPawn.h"
#include "FleetCommand.h"
#include "FighterProjectile.h"
#include "BattleAudio.h"
#include "BattleVFX.h"
#include "GameFramework/DamageType.h"
#include "Kismet/GameplayStatics.h"
#include "MissionOneDirector.h"
#include "SolidRocks.h"
#include "SpaceEffectActor.h"

AAIShip::AAIShip()
{
	PrimaryActorTick.bCanEverTick = true;

	// Heading belongs to the actor. Only the child mesh rolls into turns.
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("FlightRoot"));
	HullMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("HullMesh"));
	HullMesh->SetCollisionProfileName(TEXT("BlockAllDynamic"));
	HullMesh->SetGenerateOverlapEvents(true);
	HullMesh->SetNotifyRigidBodyCollision(true);
	HullMesh->SetupAttachment(RootComponent);
}

void AAIShip::ConfigureShip(FName InShipKey, EShipFaction InFaction, const FString& Callsign)
{
	ShipKey = InShipKey;
	Faction = InFaction;
	FlightCombat::ConfigureHullCollision(HullMesh, Faction);
	if (const FShipSpec* Found = FShipCatalog::Find(InShipKey))
	{
		Spec = *Found;
	}
	else
	{
		Spec = FShipCatalog::GetAll()[0];
	}

	const FSpaceGameConfig& Cfg = FSpaceGameConfig::Get();
	const bool bHostileSide = (Factions::IsFoe(Faction));
	Spec.MaxSpeed *= bHostileSide ? Cfg.EnemySpeedMultiplier : Cfg.AllySpeedMultiplier;
	Spec.WeaponDamage *= bHostileSide ? Cfg.EnemyDamageMultiplier : Cfg.AllyDamageMultiplier;
	const float RateMult = FMath::Max(0.1f, bHostileSide ? Cfg.EnemyFireRateMultiplier : Cfg.AllyFireRateMultiplier);
	if (Spec.Role != EAITacticalRole::LaserKiter)
	{
		Spec.FireInterval = FMath::Max(0.04f, Spec.FireInterval / RateMult);
	}

	DisplayName = Callsign.IsEmpty() ? Spec.DisplayName : Callsign;
	SetDurability(Spec.MaxHull, Spec.MaxShield);
	bDestroyed = false;
	bEscaped = false;

	PatrolAngle = FMath::FRandRange(0.f, 2.f * PI);
	OrbitDir = FMath::RandBool() ? 1.f : -1.f;
	// RS2 adds +40 ticks (1.6s) initial mount warmup so newly warped-in ships do not insta-fire.
	FireCooldown = 1.6f + FMath::FRandRange(0.2f, FMath::Max(0.4f, Spec.Role == EAITacticalRole::LaserKiter ? 1.9f : Spec.FireInterval));
	bLastHitByPlayer = false;
	LastPlayerHitTime = -100.f;
	PlayerDamageDealt = 0.f;
	CachedTarget.Reset();
	RetargetTimer = FMath::FRandRange(0.f, 0.30f);
	LaunchedWing.Reset();
	CurrentWaypointIndex = 0;
	DamageSmokeTimer = FMath::FRandRange(0.35f, 0.85f);
	ContactDamageCooldown = 0.f;

	if (UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, *Spec.MeshPath))
	{
		HullMesh->SetStaticMesh(Mesh);
		FShipCatalog::ApplyFinishes(HullMesh);
		// Compress capital ship lengths in tactical space, including collision and sockets.
		const FVector MeshExtent = Mesh->GetBoundingBox().GetExtent();
		const float Length = FMath::Max(900.f, static_cast<float>(MeshExtent.X) * 2.f);
		const float Compressed = FMath::Min(Length, Cfg.CapitalCompressStart + (Length - Cfg.CapitalCompressStart) * Cfg.CapitalCompressSlope);
		ShipLengthCm = Compressed * Spec.ModelScale * Cfg.GlobalShipScale;
		const float ScaleFactor = ShipLengthCm / Length;
		HullMesh->SetRelativeScale3D(FVector(ScaleFactor));
		HullHalfExtents = FVector(
			FMath::Max(250.f, static_cast<float>(MeshExtent.X) * ScaleFactor),
			FMath::Max(200.f, static_cast<float>(MeshExtent.Y) * ScaleFactor),
			FMath::Max(90.f,  static_cast<float>(MeshExtent.Z) * ScaleFactor));
	}

	NextWeaponIndex = 0;
	WeaponSockets.Empty();
	BaySockets.Empty();
    DamageSockets.Reset();
	for (const FName SName : HullMesh->GetAllSocketNames())
	{
		const FString Label = SName.ToString();
		if (Label.StartsWith(TEXT("Weapon_")) || Label.StartsWith(TEXT("Bay_")) || Label.StartsWith(TEXT("Engine_"))) DamageSockets.Add(SName);
        if (Label.StartsWith(TEXT("Weapon_")))
		{
			WeaponSockets.Add(SName);
		}
		else if (Label.StartsWith(TEXT("Bay_")))
		{
			BaySockets.Add(SName);
		}
	}

	bIsCarrier = Spec.Carrier.Burst > 0;
    bIsTransport = Spec.Role == EAITacticalRole::Transport;
    CarrierLaunchTimer = FMath::FRandRange(3.f, 5.f);
    CarrierLaunchRemaining = Spec.Carrier.Reserve;
    PushCooldown = FMath::FRandRange(0.f, 2.f); // Stagger a line of capitals slightly.
    NextBayIndex = 0;

	if (Spec.MaxSpeed <= 1.f)
	{
		Behavior = EAIBehavior::StationaryOutpost;
	}
	BuildParts();

	FVector Loc = GetActorLocation();
	FormationPhase = FMath::Fmod(Loc.X * .00073 + Loc.Y * .00113 + PatrolAngle, 2.0 * PI);
	Loc.Z = IsStationary() ? 0.f : FMath::Clamp(Loc.Z, -double(FlightCombat::GetFormationAltitude()), double(FlightCombat::GetFormationAltitude()));
	SetActorLocation(Loc);

	if (UCombatRegistrySubsystem* Reg = UCombatRegistrySubsystem::Get(GetWorld()))
	{
		Reg->RegisterShip(this);
	}

	AttachExhaust();
}

void AAIShip::SetDurability(float Hull, float Shield)
{
	const float Scale = Factions::IsFoe(Faction) ? FSpaceGameConfig::Get().EnemyHealthMultiplier : 1.f;
	MaxHull = CurrentHull = Hull * Scale;
	MaxShield = CurrentShield = Shield * Scale;
}

void AAIShip::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (UCombatRegistrySubsystem* Reg = UCombatRegistrySubsystem::Get(GetWorld()))
	{
		Reg->UnregisterShip(this);
	}
	Super::EndPlay(EndPlayReason);
}

bool AAIShip::WasCreditedToPlayer(float WorldTime) const
{
	const float TotalHP = FMath::Max(1.f, MaxShield + MaxHull);
	return (WorldTime - LastPlayerHitTime <= 6.5f) || (PlayerDamageDealt >= TotalHP * 0.25f);
}

void AAIShip::AttachExhaust()
{
	if (UBattleVFX* FX = GetWorld()->GetSubsystem<UBattleVFX>())
	{
		const float Scale = Behavior == EAIBehavior::StationaryOutpost ? 0.f :
			FMath::Clamp(ShipLengthCm / (1600.f * HullMesh->GetRelativeScale3D().X), 0.5f, 5.5f);
		FX->AttachEngines(HullMesh, FShipCatalog::FactionAccent(Faction), Scale);
	}
}

void AAIShip::TriggerWarpOut()
{
	if (bDestroyed) return;
	Behavior = EAIBehavior::Retreat;
	RetreatTimer = 0.f;
	bWarpingOut = true;
}

void AAIShip::ForceExplode(bool bSplashEnemies)
{
	if (bDestroyed) return;
	bDestroyed = true;
	HullMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	if (UCombatRegistrySubsystem* Reg = UCombatRegistrySubsystem::Get(GetWorld()))
	{
		Reg->UnregisterShip(this);
	}
	if (ShipLengthCm > 4500.f || IsStationary() || bIsCarrier || Spec.Role == EAITacticalRole::EscortScreen)
    {
        DyingDuration = ShipLengthCm >= 6000.f || bIsCarrier || IsStationary() ? 4.2f : 3.f;
        SnapTime = DyingDuration * .42f;
        DamageSmokeTimer = .05f;
        HullMesh->SetCustomPrimitiveDataFloat(4, 1.f);
        if (auto* FX = GetWorld()->GetSubsystem<UBattleVFX>()) FX->Throttle(HullMesh, 0.f, false);
    }
    else
    {
        // Light craft snap at once. Their two halves tumble out of the fireball.
        DyingDuration = 1.9f;
        BreakHull();
        if (auto* FX = GetWorld()->GetSubsystem<UBattleVFX>()) FX->Throttle(HullMesh, 0.f, false);
        ASpaceEffectActor::SpawnExplosion(GetWorld(), GetActorLocation(), Spec.ExplosionScale);
        ASpaceEffectActor::SpawnWreckage(GetWorld(), GetActorLocation(), Velocity, Faction, ShipLengthCm);
    }

    if (bSplashEnemies)
	{
		const FVector MyLoc = GetActorLocation();
		constexpr float SplashRadius = 5000.f;
		constexpr float PeakSplashDamage = 420.f;
		TArray<AAIShip*> Nearby;
		if (UCombatRegistrySubsystem* Reg = UCombatRegistrySubsystem::Get(GetWorld()))
		{
			Reg->QueryShipsNear(MyLoc, SplashRadius, Nearby);
		}
		for (AAIShip* Other : Nearby)
		{
			if (!Other || Other == this || Other->bDestroyed || Other->Faction == Faction) continue;
			const float Dist = FVector::Dist(MyLoc, Other->GetActorLocation());
			if (Dist < SplashRadius)
			{
				const float Falloff = FMath::Lerp(1.0f, 0.35f, FMath::Clamp(Dist / SplashRadius, 0.f, 1.f));
				UGameplayStatics::ApplyDamage(Other, PeakSplashDamage * Falloff, nullptr, this, UDamageType::StaticClass());
			}
		}
	}

	if (TActorIterator<AMissionOneDirector> It(GetWorld()); It)
	{
		It->NotifyShipDestroyed(this);
	}
	if (DyingDuration <= 0) SetLifeSpan(0.05f);
}

float AAIShip::TakeDamage(float DamageAmount, const FDamageEvent& DamageEvent,
                          AController* EventInstigator, AActor* DamageCauser)
{
	const float Applied = Super::TakeDamage(DamageAmount, DamageEvent, EventInstigator, DamageCauser);
	if (bDestroyed || DamageAmount <= 0.f) return 0.f;

	const auto* Shot = Cast<AFighterProjectile>(DamageCauser);
    const bool Ion = Shot && Shot->IsPlayerOwned() && Shot->GetStyle() == EShotStyle::Ion;
    TimeSinceHit = FMath::Min(TimeSinceHit, Ion ? -2.5f : 0.f);
    if (ShipLengthCm < 3000 && EvasionTimer <= 0)
    {
        if (bAce || Elite == EElite::Duelist) AceRoll = .7f;
        EvasionTimer = 1.6f;
        const float Z = GetActorLocation().Z;
        const float Side = DamageCauser && DamageCauser->GetActorLocation().Z < Z ? 1.f : -1.f;
        EvadeZ = Z + Side*FMath::FRandRange(1400.f,2200.f);
        if (FMath::Abs(EvadeZ) > FlightCombat::GetFormationAltitude()) EvadeZ = Z - Side*1600.f;
    }
	float EffectiveDamage = DamageAmount * IncomingDamageMultiplier;
	if (ShelterTime > 0.f) EffectiveDamage *= .6f;
	if (Elite == EElite::Duelist && AceRoll > 0.f && AceRoll < .68f) EffectiveDamage *= .5f;
	if (bAce)
	{
		// The duel belongs to the pilot. A roll spoils most of the aim, and no single hit ends it.
		if (!Shot || !Shot->IsPlayerOwned()) EffectiveDamage *= .2f;
		if (AceRoll > 0.f && AceRoll < .68f) EffectiveDamage *= .3f;
		EffectiveDamage = FMath::Min(EffectiveDamage, MaxHull * .12f);
	}
	if (DamageCauser && (Cast<AFighterPawn>(DamageCauser) || Cast<AFighterPawn>(DamageCauser->GetOwner())))
	{
		bLastHitByPlayer = true;
		LastPlayerHitTime = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.f;
		PlayerDamageDealt += EffectiveDamage;
	}
	float Remainder = EffectiveDamage;

	if (CurrentShield > 0.f)
	{
		const float Bonus = Ion ? 1.55f : 1.f;
        const float Absorbed = FMath::Min(CurrentShield, Remainder * Bonus);
		CurrentShield -= Absorbed;
		Remainder = FMath::Max(0.f, Remainder - Absorbed/Bonus);
		const float RippleScale = FMath::Clamp(ShipLengthCm / 1500.f, 0.8f, 5.2f);
		if (CurrentShield <= 0.f)
		{
			UBattleAudio::Play(GetWorld(), TEXT("ShieldBreak"), GetActorLocation(), .34f, .18f);
			// Some light craft peel away when their shield goes, then rejoin the attack.
			if (ShipLengthCm < 3000 && !bIsTransport && FallBackCooldown <= 0.f && FMath::FRand() < (bIsCarrierCraft ? .30f : .50f))
			{
				FallBackTimer = FMath::FRandRange(1.8f, 2.8f);
				FallBackCooldown = 9.f;
			}
			ASpaceEffectActor::SpawnShieldRipple(GetWorld(), GetActorLocation(),
			                                     FLinearColor(0.82f, 0.96f, 1.0f),
			                                     RippleScale * 1.25f, this, DamageCauser);
		}
		else
		{
			ASpaceEffectActor::SpawnShieldRipple(GetWorld(), GetActorLocation(),
			                                     FShipCatalog::FactionAccent(Faction),
			                                     RippleScale, this, DamageCauser);
		}
	}
	if (Remainder > 0.f)
	{
		HitFlash = 1.f;
        CurrentHull = FMath::Max(0.f, CurrentHull - Remainder);
        if (Parts.Num() && CurrentHull > 0.f && DamageEvent.IsOfType(FPointDamageEvent::ClassID))
            DamagePart(static_cast<const FPointDamageEvent&>(DamageEvent).HitInfo.ImpactPoint, Remainder, Shot && Shot->IsPlayerOwned());
		UBattleAudio::Play(GetWorld(), TEXT("HullHit"), GetActorLocation(), 0.22f, 0.12f);
	}
	CheckStationPhase();
    if (bAceFlees && CurrentHull <= MaxHull * .3f)
	{
		bAceFlees = false;
		CurrentHull = FMath::Max(CurrentHull, MaxHull * .1f);
		IncomingDamageMultiplier = 0.f;
		TriggerWarpOut();
		if (TActorIterator<AMissionOneDirector> It(GetWorld()); It) It->NotifyAceBeaten(this);
		return Applied;
	}
    if (CurrentHull <= 0.f)
	{
		ForceExplode(Spec.bIsRammer);
	}
	return Applied;
}

AActor* AAIShip::AcquireTarget()
{
	auto IsTargetValid = [this](AActor* Cand) -> bool
	{
		if (!IsValid(Cand)) return false;
		if (const AAIShip* S = Cast<AAIShip>(Cand))
		{
			return !S->bDestroyed && !S->bEscaped && !S->bArriving && S->Faction != Faction && S->bCutsceneShip == bCutsceneShip;
		}
		if (const AFighterPawn* P = Cast<AFighterPawn>(Cand))
		{
			return Factions::IsFoe(Faction) && !bCutsceneShip && !P->bDestroyed && !P->IsInCutscene();
		}
		return false;
	};

	if (bAce || Elite == EElite::Duelist)
	{
		AActor* Pilot = UGameplayStatics::GetPlayerPawn(GetWorld(), 0);
		if (IsTargetValid(Pilot)) return (CachedTarget = Pilot).Get();
	}
	if (bWingOrdered && IsTargetValid(WingTarget.Get())) return (CachedTarget = WingTarget).Get();
	AActor* Existing = CachedTarget.Get();
	if ((TwinState == ETwinboomState::Charging || TwinState == ETwinboomState::Sweeping) && IsTargetValid(Existing)) return Existing;
	if (RetargetTimer > 0.f && IsTargetValid(Existing))
	{
		const float Dist = FVector::Dist2D(GetActorLocation(), Existing->GetActorLocation());
		if ((Behavior != EAIBehavior::HoldBase || Dist <= DefenseRadius) &&
		    (Behavior != EAIBehavior::EscortToJump || Dist <= 18000.f) &&
		    (Behavior != EAIBehavior::TransportRun || Dist <= Spec.WeaponRange * 0.72f))
		{
			return Existing;
		}
	}

	RetargetTimer = FMath::FRandRange(0.25f, 0.42f);
	const FVector MyLoc = GetActorLocation();
	AActor* Best = nullptr;
	float BestScore = TNumericLimits<float>::Max();
	using Role = EAITacticalRole;
    const bool bGuard = Order == ECarrierOrder::EscortCarrier && ParentCarrier.IsValid();
    AActor* Focus = WingTarget.Get();
    const float FocusWeight = IsTargetValid(Focus) ? .42f : .82f; // A wing holds together on its target.
    if (!IsTargetValid(Focus)) Focus = SquadFocusTarget.Get();
    if (!IsTargetValid(Focus) && SquadLeader.IsValid() && !SquadLeader->bDestroyed && SquadLeader.Get() != this)
        Focus = SquadLeader->CachedTarget.Get();
    // Ships behind a rock can wait.
    auto Hidden = [&](const AActor* Cand){ return SolidRocks::Blocks(GetWorld(), MyLoc, Cand->GetActorLocation()); };

	auto ScoreShip = [&](AAIShip* Cand)
	{
		if (!Cand || Cand->bDestroyed || Cand->bEscaped || Cand->bArriving || Cand->Faction == Faction || Cand->bCutsceneShip != bCutsceneShip) return;
		float Dist = FVector::Dist2D(MyLoc, Cand->GetActorLocation());
		const bool bInRange = Dist <= Spec.WeaponRange;
		if (Behavior == EAIBehavior::HoldBase && Dist > DefenseRadius) return;
		if (Behavior == EAIBehavior::EscortToJump && Dist > 18000.f) return;
		if (Behavior == EAIBehavior::TransportRun && Dist > Spec.WeaponRange * 0.72f) return;

		const bool Large = Cand->ShipLengthCm > 4000 || Cand->IsStationary() || Cand->bIsCarrier;
        const bool Dangerous = Cand->Spec.Role == Role::Bomber || Cand->Spec.Role == Role::Rammer || Cand->Spec.Role == Role::LaserKiter;
        const auto* Victim = Cast<AAIShip>(Cand->CachedTarget.Get());
        const bool Threat = Victim && (Victim->bIsAlliedObjective || Victim->bIsCarrier || Victim->Spec.Role == Role::CapitalLine);
        if (bGuard)
        {
            Dist = FVector::Dist2D(Cand->GetActorLocation(), ParentCarrier->GetActorLocation());
            if (Dist > 30000) return;
            if (Dangerous) Dist *= .42f;
        }
        if (Spec.Role != Role::Carrier)
        {
            switch (Spec.Role)
            {
            case Role::Rammer: if (Large) Dist *= .28f; break;
            case Role::Bomber: Dist *= Large ? .55f : Cand->Spec.Role == Role::Interceptor ? 1.35f : 1.f; break;
            case Role::Interceptor: Dist *= Threat ? .70f : Dangerous ? .78f : !Large ? .85f : 1.f; break;
            case Role::StrikeFighter: if (Cand->CurrentHull < Cand->MaxHull || Cand->Spec.Role == Role::EscortScreen) Dist *= .85f; break;
            case Role::LaserKiter: Dist *= Large ? .8f : Cand->ShipLengthCm > 2200 ? .9f : 1.f; break;
            case Role::EscortScreen: Dist *= Dangerous && Threat ? .68f : Cand->Spec.Role == Role::EscortScreen ? .85f : 1.f; break;
            case Role::CapitalLine: if (Large) Dist *= .72f; else if (bInRange) Dist *= .88f; break;
            default: break;
            }
            if (Cand == Focus && (bInRange || FocusWeight < .5f || Order == ECarrierOrder::StrikeWing)) Dist *= FocusWeight;
            if (Cand->CurrentShield <= 0) Dist *= .84f;
            if (Victim == this) Dist *= .75f; // Answer whoever is shooting at us.
            if (bInRange) Dist *= .5f;
            if (Cand == Existing) Dist *= .82f;
        }
        if (Cand->IncomingDamageMultiplier < .4f) Dist *= 3.f; // Shielded from outside: shoot the source instead.
        if (Dist < BestScore && bInRange && Hidden(Cand)) Dist *= 1.9f;
        if (Dist < BestScore)
		{
			BestScore = Dist;
			Best = Cand;
		}
	};

	if (const UCombatRegistrySubsystem* Reg = UCombatRegistrySubsystem::Get(GetWorld()))
	{
		for (const TWeakObjectPtr<AAIShip>& Ptr : Reg->GetEnemies(Faction))
		{
			ScoreShip(Ptr.Get());
		}
	}
	else
	{
		for (TActorIterator<AAIShip> It(GetWorld()); It; ++It) ScoreShip(*It);
	}

	if (Factions::IsFoe(Faction) && !bCutsceneShip)
	{
		if (AFighterPawn* Player = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0)))
		{
			if (!Player->bDestroyed && !Player->IsInCutscene())
			{
				const float Range = FVector::Dist2D(MyLoc, Player->GetActorLocation());
				float Dist = Range * (Range <= Spec.WeaponRange ? 0.55f : 1.1f);
				if (Spec.Role == Role::Carrier) Dist = Range;
                else if (Player == Existing) Dist *= .82f;
                if (Spec.Role == Role::LaserKiter) Dist *= .8f;
                if (Player == Focus) Dist *= FocusWeight;
                // Keep a large fleet from stacking every gun on one fighter.
                // Surplus attackers peel off a few at a time.
                if (const auto* Command = GetWorld()->GetSubsystem<UFleetCommandSubsystem>(); Command && !bGuard)
                    if (Player != Existing ? Command->IsPilotCrowded() : Command->IsPilotSwarmed() && FMath::FRand() < .3f) Dist *= 4.f;
                if (bGuard) Dist = FVector::Dist2D(ParentCarrier->GetActorLocation(), Player->GetActorLocation())*.45f;
				if (Range <= Spec.WeaponRange && Hidden(Player)) Dist *= 1.9f;
				if (Dist < BestScore)
				{
					BestScore = Dist;
					Best = Player;
				}
			}
		}
	}
	CachedTarget = Best;
	return Best;
}

void AAIShip::FireAt(AActor* Target)
{
	if (!Target || !GetWorld() || Spec.WeaponDamage <= 0.f || PartsLeft(EShipPart::Gun) <= 0.f) return;

	const FVector TargetLoc = Target->GetActorLocation();
	// RS2 speed calibration (1437.5 cm/s per RS2 unit @ 25 Hz):
	//   Grade 1 straight pulse:  Terran 7 (10062),  Katuri 10 (14375)
	//   Grade 2 boomerang seeker: Terran 6 (8625), Katuri 9  (12937)  -- strictly slower than Grade 1
	//   Grade 3 straight turret: 12 (17250)
	//   Grade 4 guided rocket:   Terran 7 (10062),  Katuri 8  (11500)
	const FSpaceGameConfig& Cfg = FSpaceGameConfig::Get();
	auto ClassifyMount = [this, &Cfg](int32 SocketIdx, EFlightRound& OutRound, FLinearColor& OutColor,
	                                  float& OutSpeed, FName& OutCue)
	{
		OutRound = EFlightRound::Plasma;
		OutColor = FShipCatalog::FactionBolt(Faction);
		OutSpeed = Cfg.CapitalTurretSpeed;
		OutCue = TEXT("Cannon");

		if (bAce)
		{
			// Every third burst is a fan of seekers.
			OutRound = AceBurst % 3 == 2 ? EFlightRound::Seeker : EFlightRound::Plasma;
			OutColor = FLinearColor(.72f, .05f, 1.f);
			OutSpeed = OutRound == EFlightRound::Seeker ? Cfg.TerranSeekerSpeed : Cfg.CapitalTurretSpeed;
			OutCue = OutRound == EFlightRound::Seeker ? TEXT("Seeker") : TEXT("Cannon");
		}
		else if (Spec.Faction == EShipFaction::Aurean)
		{
			// One colour for the whole fleet: light craft pulse, strike craft seek, lances fire rockets.
			const bool bPulse = ShipKey == TEXT("glint") || ShipKey == TEXT("shard");
			const bool bSeeker = ShipKey == TEXT("halo") || ShipKey == TEXT("eclipse");
			const bool bRocket = ShipKey == TEXT("scepter") || ShipKey == TEXT("obelisk");
			OutRound = bPulse ? EFlightRound::Pulse : bSeeker ? EFlightRound::Seeker : bRocket ? EFlightRound::Rocket : EFlightRound::Plasma;
			OutSpeed = bPulse ? Cfg.TerranPulseSpeed : bSeeker ? Cfg.TerranSeekerSpeed : bRocket ? Cfg.TerranRocketSpeed : Cfg.CapitalTurretSpeed;
			OutCue = bPulse ? TEXT("Pulse") : bSeeker ? TEXT("Seeker") : bRocket ? TEXT("Rocket") : TEXT("CapitalTurret");
		}
		else if (ShipKey == TEXT("dart") || ShipKey == TEXT("kestrel"))
		{
			OutRound = EFlightRound::Pulse;
			OutColor = FLinearColor(1.0f, 0.60f, 0.03f);
			OutSpeed = Cfg.TerranPulseSpeed;
			OutCue = TEXT("Pulse");
		}
		else if (ShipKey == TEXT("anvil"))
		{
			OutRound = EFlightRound::Pulse;
			OutColor = FLinearColor(1.0f, 0.14f, 0.08f);
			OutSpeed = Cfg.TerranPulseSpeed;
			OutCue = TEXT("Pulse");
		}
		else if (ShipKey == TEXT("hornet"))
		{
			OutRound = EFlightRound::Seeker;
			OutColor = FLinearColor(0.95f, 0.008f, 0.27f);
			OutSpeed = Cfg.TerranSeekerSpeed;
			OutCue = TEXT("Seeker");
		}
		else if (ShipKey == TEXT("corsair"))
		{
			OutRound = EFlightRound::Seeker;
			OutColor = FLinearColor(1.0f, 0.33f, 0.02f);
			OutSpeed = Cfg.TerranSeekerSpeed;
			OutCue = TEXT("Seeker");
		}
		else if (ShipKey == TEXT("mite") || ShipKey == TEXT("sickle"))
		{
			OutRound = EFlightRound::Seeker;
			OutColor = FLinearColor(0.08f, 1.0f, 0.62f);
			OutSpeed = Cfg.KaturiSeekerSpeed;
			OutCue = TEXT("Seeker");
		}
		else if (ShipKey == TEXT("bulwark") || ShipKey == TEXT("halberd") || ShipKey == TEXT("fortress") ||
		         (ShipKey == TEXT("outpost") && SocketIdx > 0))
		{
			OutRound = EFlightRound::Rocket;
			OutColor = FLinearColor(1.0f, 0.14f, 0.02f);
			OutSpeed = Cfg.TerranRocketSpeed;
			OutCue = TEXT("Rocket");
		}
		else if (ShipKey == TEXT("scarab") || ShipKey == TEXT("talon") ||
		         ((ShipKey == TEXT("manta") || ShipKey == TEXT("citadel")) && (SocketIdx & 1) == 1))
		{
			OutRound = EFlightRound::Rocket;
			OutColor = FLinearColor(0.20f, 0.86f, 1.0f);
			OutSpeed = Cfg.KaturiRocketSpeed;
			OutCue = TEXT("Rocket");
		}
		else if (ShipKey == TEXT("thorn") || ShipKey == TEXT("flint"))
		{
			OutRound = EFlightRound::Pulse;
			OutSpeed = Cfg.TerranPulseSpeed * (ShipKey == TEXT("thorn") ? 1.4f : 1.f);
			OutCue = TEXT("Pulse");
		}
		else if (ShipKey == TEXT("thistle") || ShipKey == TEXT("beryl"))
		{
			OutRound = EFlightRound::Seeker;
			OutSpeed = ShipKey == TEXT("thistle") ? Cfg.KaturiSeekerSpeed : Cfg.TerranSeekerSpeed;
			OutCue = TEXT("Seeker");
		}
		else if (ShipKey == TEXT("foxglove") || ShipKey == TEXT("willow") || ShipKey == TEXT("jasper") || ShipKey == TEXT("obsidian"))
		{
			OutRound = EFlightRound::Rocket;
			OutSpeed = Faction == EShipFaction::Syrrith ? Cfg.KaturiRocketSpeed : Cfg.TerranRocketSpeed;
			OutCue = TEXT("Rocket");
		}
		else if (ShipLengthCm > 3500.f || ShipKey == TEXT("outpost") || ShipKey == TEXT("citadel"))
		{
			OutRound = EFlightRound::Plasma;
			static const FLinearColor Plasma[Factions::Count] = {{.06f, .28f, 1.f}, {1.f, .08f, .02f}, {.10f, 1.f, .04f}, {.42f, .06f, 1.f}, {1.f, .62f, .10f}};
			OutColor = Plasma[int32(Faction)];
			OutSpeed = Cfg.CapitalTurretSpeed;
			OutCue = TEXT("CapitalTurret");
		}
	};

	FVector TargetVelocity = FVector::ZeroVector;
	if (const AAIShip* Ship = Cast<AAIShip>(Target)) TargetVelocity = Ship->GetVelocityVector();
	if (const AFighterPawn* Player = Cast<AFighterPawn>(Target)) TargetVelocity = Player->GetVelocityVector();

	if (Spec.Role == EAITacticalRole::LaserKiter)
	{
		FlightCombat::FireTwinLaser(*HullMesh, TargetLoc, Spec.WeaponDamage, false);
		return;
	}

	// Fire one mount per cycle (alternating barrels/turrets) at RS2 per-mount cadence.
	const float DamagePerShot = Spec.WeaponDamage;
	bool bPlayedAudio = false;

	auto SpawnBolt = [this, &bPlayedAudio, TargetLoc, TargetVelocity, DamagePerShot, Target, &ClassifyMount](const FVector& Origin, int32 SocketIdx)
	{
		EFlightRound Round;
		FLinearColor Color;
		float BoltSpeed;
		FName Cue;
		ClassifyMount(SocketIdx, Round, Color, BoltSpeed, Cue);

		if (!bPlayedAudio)
		{
			UBattleAudio::Play(GetWorld(), Cue, GetActorLocation(), Round == EFlightRound::Rocket ? 0.42f : 0.21f);
			bPlayedAudio = true;
		}

		FVector Dir = FVector::ForwardVector;

		if (Round == EFlightRound::Seeker)
		{
			// RS2 Grade 2 pursuit: zero predictive lead — launches directly toward current target position.
			Dir = (TargetLoc - Origin).GetSafeNormal();
		}
		else if (Round == EFlightRound::Rocket)
		{
			// RS2 Grade 4 rocket: launches along hull/mount heading; target attaches after launch.
			if (IsStationary())
			{
				const FVector Outward = (Origin - GetActorLocation()).GetSafeNormal2D();
				Dir = Outward.IsNearlyZero() ? (TargetLoc - Origin).GetSafeNormal() : Outward;
			}
			else
			{
				const FVector Fwd = GetActorForwardVector().GetSafeNormal2D();
				const float SideSign = FMath::Sign(FVector::DotProduct(Origin - GetActorLocation(), GetActorRightVector()));
				Dir = Fwd.RotateAngleAxis(SideSign * 14.f, FVector::UpVector);
			}
		}
		else
		{
			// RS2 Grades 1 and 3 straight shots: 80% earliest positive intercept when > 1 tick, else direct aim.
			const FVector AimPoint = FlightCombat::InterceptStraightRS2(Origin, TargetLoc, TargetVelocity, BoltSpeed);
			const float Spread = bCutsceneShip ? 2.5f : 1.0f;
			Dir = (AimPoint - Origin).GetSafeNormal().RotateAngleAxis(
				FMath::FRandRange(-Spread, Spread), FVector::UpVector);
		}

		if (Dir.IsNearlyZero())
		{
			Dir = GetActorForwardVector().GetSafeNormal2D();
		}

		const EShotStyle Style = Cue == TEXT("CapitalTurret") ? EShotStyle::Ion : EShotStyle::Cannon;
		ASpaceEffectActor::SpawnMuzzleFlash(GetWorld(), Origin + Dir * 90.f, Dir, Color, ShipLengthCm > 4500.f ? 1.35f : 0.85f,
		                                    Round == EFlightRound::Rocket ? EShotStyle::Rocket : Round == EFlightRound::Seeker ? EShotStyle::Seeker :
		                                    Round == EFlightRound::Pulse ? EShotStyle::Pulse : Style, Velocity);
		FActorSpawnParameters Params;
		Params.Owner = this;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		if (AFighterProjectile* Bolt = GetWorld()->SpawnActor<AFighterProjectile>(
			AFighterProjectile::StaticClass(),
			Origin + Dir * 100.f,
			Dir.Rotation(), Params))
		{
			Bolt->InitProjectile(this, Dir * BoltSpeed, Color, Faction,
			                     DamagePerShot,
			                     ShipLengthCm > 4500.f ? 1.45f : 0.88f,
			                     Style);
			Bolt->ConfigureRound(Round, Target);
		}
	};

	if (WeaponSockets.Num() > 0)
	{
		if (StationPhase == 2)
            for (int32 I=0; I<WeaponSockets.Num() && WeaponSockets[NextWeaponIndex].ToString().Contains(TEXT("Flank")); ++I)
                NextWeaponIndex = (NextWeaponIndex+1)%WeaponSockets.Num();
        const int32 Idx = NextWeaponIndex;
		SpawnBolt(HullMesh->GetSocketTransform(WeaponSockets[Idx], RTS_World).GetLocation(), Idx);
		NextWeaponIndex = (NextWeaponIndex + 1) % WeaponSockets.Num();
	}
	else
	{
		SpawnBolt(GetActorLocation() + GetActorForwardVector() * (ShipLengthCm * 0.56f), 0);
	}
}

float AAIShip::NextFireDelay(float Low, float High) const
{
	return Spec.Role == EAITacticalRole::LaserKiter ? Spec.FireInterval : Spec.FireInterval * FMath::FRandRange(Low, High) / (StationPhase == 2 ? 1.15f : 1.f) / FMath::Max(.1f, PartsLeft(EShipPart::Gun));
}

void AAIShip::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (bDestroyed && DyingDuration > 0) return TickWreck(DeltaTime);
    if (bDestroyed || bEscaped || bArriving) return;
    const float DrivePower = FMath::Lerp(.3f, 1.f, PartsLeft(EShipPart::Drive));
    TurnRate = Spec.TurnRateDeg * DrivePower;
    TickParts(DeltaTime);
    TacticalHeight.Reset();
    PhasePulse = FMath::Max(0.f, PhasePulse-DeltaTime);
    HitFlash = FMath::Max(0.f, HitFlash-DeltaTime/.18f);
    EvasionTimer -= DeltaTime;
    bSprint = false;

	const float Dt = FMath::Min(DeltaTime, 0.05f);
	TimeSinceHit += Dt;
	ShelterTime -= Dt;
	FallBackTimer -= Dt;
	FallBackCooldown -= Dt;
	RetargetTimer = FMath::Max(0.f, RetargetTimer - Dt);
	FireCooldown = FMath::Max(0.f, FireCooldown - Dt);
	ContactDamageCooldown = FMath::Max(0.f, ContactDamageCooldown - Dt);

	// RS2 P1: damaged hulls emit periodic fire/smoke sparks proportional to missing hull.
	if (!bCutsceneShip && MaxHull > 0.f && CurrentHull < MaxHull * 0.72f)
	{
		DamageSmokeTimer -= Dt;
		if (DamageSmokeTimer <= 0.f)
		{
			const float HullRatio = FMath::Clamp(CurrentHull / MaxHull, 0.f, 1.f);
			DamageSmokeTimer = FMath::Lerp(0.18f, 0.85f, HullRatio) * FMath::FRandRange(0.75f, 1.3f);
			const float R = ShipLengthCm * 0.28f;
			const FVector SparkLoc = GetActorLocation() + FVector(FMath::FRandRange(-R, R), FMath::FRandRange(-R, R), 0.f);
			ASpaceEffectActor::SpawnHitSpark(GetWorld(), SparkLoc, FLinearColor(1.0f, 0.42f, 0.12f),
			                                 FMath::Clamp(ShipLengthCm / 1800.f, 0.75f, 2.2f));
		}
	}

	// RS2 C12: opposing hulls exchange contact damage ONLY on true 3D hull-volume overlap
	// so pilots and ships can fly cleanly under or over enemies without phantom collisions.
	if (!bCutsceneShip && ContactDamageCooldown <= 0.f && Spec.ContactDamage > 0.f)
	{
		const FVector MyLoc = GetActorLocation();
		const float MyYaw = static_cast<float>(GetActorRotation().Yaw);
		if (Factions::IsFoe(Faction))
		{
			if (AFighterPawn* Player = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0)))
			{
				if (!Player->bDestroyed && !Player->IsInCutscene())
				{
					if (FlightCombat::HullsOverlap3D(MyLoc, MyYaw, HullHalfExtents,
					                                 Player->GetActorLocation(), Player->GetHullHalfExtents()))
					{
						ContactDamageCooldown = 1.0f;
						const FVector Away = (Player->GetActorLocation() - MyLoc).GetSafeNormal2D();
						Player->ApplyContactKnockback(Away.IsNearlyZero() ? FVector::ForwardVector : Away, 2200.f);
						UGameplayStatics::ApplyDamage(Player, Spec.ContactDamage, nullptr, this, UDamageType::StaticClass());
						UGameplayStatics::ApplyDamage(this, 70.f, nullptr, Player, UDamageType::StaticClass());
						if (bDestroyed) return;
					}
				}
			}
		}
		if (UCombatRegistrySubsystem* Reg = UCombatRegistrySubsystem::Get(GetWorld()))
		{
			TArray<AAIShip*> Nearby;
			Reg->QueryShipsNear(MyLoc, ShipLengthCm + 4500.f, Nearby);
			for (AAIShip* Other : Nearby)
			{
				if (!Other || Other == this || Other->bDestroyed || Other->bEscaped || Other->bArriving || Other->bCutsceneShip || Other->Faction == Faction) continue;
				if (FlightCombat::HullsOverlap3D(MyLoc, MyYaw, HullHalfExtents,
				                                 Other->GetActorLocation(), Other->HullHalfExtents))
				{
					ContactDamageCooldown = 1.0f;
					Other->ContactDamageCooldown = 1.0f;
					const float MyDmg = Spec.ContactDamage;
					const float TheirDmg = Other->Spec.ContactDamage;
					UGameplayStatics::ApplyDamage(Other, MyDmg, nullptr, this, UDamageType::StaticClass());
					UGameplayStatics::ApplyDamage(this, TheirDmg, nullptr, Other, UDamageType::StaticClass());
					if (bDestroyed) return;
					break;
				}
			}
		}
	}

	const FSpaceGameConfig& Cfg = FSpaceGameConfig::Get();
	if (!bCutsceneShip && TimeSinceHit >= Cfg.AIShieldRegenDelay && CurrentShield < MaxShield)
	{
		CurrentShield = FMath::Min(MaxShield, CurrentShield + Cfg.AIShieldRegenPerSec * Dt);
	}

	TickHangar(Dt);
    HullMesh->SetCustomPrimitiveDataVector4f(4, FVector4f(StationPhase >= 2 ? 1.f : 1.f-CurrentHull/FMath::Max(MaxHull,1.f), HitFlash, GlowPulse, 0.f));
    GlowPulse = 0.f;
    if (StationPhase == 2 && DamageSmokeTimer > .2f) DamageSmokeTimer = .2f;
    if (LaunchClearTimer > 0)
    {
        LaunchClearTimer -= Dt;
        HullMesh->SetRelativeRotation(FRotator(0,0,OrbitDir*26*FMath::Sin(LaunchClearTimer*4.18f)));
        HoldOffRocks();
        AddActorWorldOffset(Velocity*Dt);
        return;
    }
    if (Order != ECarrierOrder::Free && (!ParentCarrier.IsValid() || ParentCarrier->bDestroyed))
    {
        Order = ECarrierOrder::Free;
        SquadFocusTarget.Reset();
        Behavior = EAIBehavior::Combat;
    }

    // Hold fire while a rock covers the target.
    if (FireCooldown <= .15f && CachedTarget.IsValid() && TwinState != ETwinboomState::Charging && SolidRocks::Blocks(GetWorld(), GetActorLocation(), CachedTarget->GetActorLocation()))
        FireCooldown = Spec.Role == EAITacticalRole::LaserKiter ? .75f : .15f;

    // Stationary outposts stay anchored and fire 360° defense volleys.
	if (Behavior == EAIBehavior::StationaryOutpost || (bCutsceneShip && Behavior == EAIBehavior::Combat))
	{
		AActor* Target = AcquireTarget();
		if (Target && FireCooldown <= 0.f && FVector::Dist2D(GetActorLocation(), Target->GetActorLocation()) <= Spec.WeaponRange)
		{
			FireAt(Target);
			FireCooldown = NextFireDelay(0.85f, 1.2f);
		}
		return;
	}

	// Patrols and regrouping wings break formation for any enemy they could shoot,
	// or as soon as someone shoots at them.
	if (!bCutsceneShip && Spec.WeaponDamage > 0.f &&
	    (Behavior == EAIBehavior::Patrol || Behavior == EAIBehavior::RegroupAtOutpost))
	{
		if (const AActor* Threat = AcquireTarget())
		{
			const float Dist = FVector::Dist2D(GetActorLocation(), Threat->GetActorLocation());
			if (Dist < Spec.WeaponRange * .9f || (TimeSinceHit < 1.f && Dist < Spec.WeaponRange * 1.6f))
				Behavior = EAIBehavior::Combat;
		}
	}

	float StrafeSpeed = 0.f;
	FVector DesiredDir = GetActorForwardVector();
	DesiredDir.Z = 0.f;
	float DesiredSpeed = Spec.MaxSpeed;

	if (Spec.Role == EAITacticalRole::LaserKiter && Behavior != EAIBehavior::Retreat)
    {
        SteerTwin(AcquireTarget(), Dt, DesiredDir, DesiredSpeed, StrafeSpeed);
    }
    else if (Behavior == EAIBehavior::Retreat)
    {
        RetreatTimer += Dt;
		DesiredDir = FVector::ForwardVector;
		DesiredSpeed = Spec.MaxSpeed * 2.2f;
		if (RetreatTimer >= 4.2f && bWarpingOut)
		{
			ASpaceEffectActor::SpawnWarpFlash(GetWorld(), GetActorLocation(),
			                                  FShipCatalog::FactionAccent(Faction),
			                                  FMath::Clamp(ShipLengthCm / 2000.f, 0.9f, 4.0f));
			bDestroyed = true;
			Destroy();
			return;
		}
	}
	else if (Behavior == EAIBehavior::EscortToJump)
	{
		const FVector ToJump(JumpPointLocation.X - GetActorLocation().X, JumpPointLocation.Y - GetActorLocation().Y, 0.f);
		if (ToJump.Size2D() < 2600.f)
		{
			bEscaped = true;
			ASpaceEffectActor::SpawnWarpFlash(GetWorld(), GetActorLocation(),
			                                  FLinearColor(1.0f, 0.85f, 0.28f),
			                                  FMath::Clamp(ShipLengthCm / 1800.f, 1.2f, 3.8f));
			if (TActorIterator<AMissionOneDirector> It(GetWorld()); It)
			{
				It->NotifyShipEscaped(this);
			}
			Destroy();
			return;
		}
		DesiredDir = ToJump.GetSafeNormal();
		DesiredSpeed = bClearToJump ? 4800.f : FMath::Clamp(Spec.MaxSpeed, 1875.f, 2880.f);

		if (AActor* Threat = AcquireTarget())
		{
			if (FireCooldown <= 0.f && FVector::Dist2D(GetActorLocation(), Threat->GetActorLocation()) < Spec.WeaponRange)
			{
				FireAt(Threat);
				FireCooldown = NextFireDelay(0.9f, 1.3f);
			}
		}
	}
	else if (Behavior == EAIBehavior::TransportRun)
	{
		const FVector ToJump(JumpPointLocation.X - GetActorLocation().X, JumpPointLocation.Y - GetActorLocation().Y, 0.f);
		const float DockDist = (Faction == EShipFaction::Katuri) ? 9200.f : 2800.f;
		if (ToJump.Size2D() < DockDist)
		{
			bEscaped = true;
			const FLinearColor FlashCol = (Factions::IsFoe(Faction))
				? FLinearColor(1.0f, 0.42f, 0.18f)
				: FLinearColor(0.32f, 0.96f, 0.86f);
			ASpaceEffectActor::SpawnWarpFlash(GetWorld(), GetActorLocation(), FlashCol,
			                                  FMath::Clamp(ShipLengthCm / 1800.f, 1.2f, 3.8f));
			if (TActorIterator<AMissionOneDirector> It(GetWorld()); It)
			{
				if (Factions::IsFoe(Faction))
				{
					It->NotifyEnemyTransportEscaped(this);
				}
				else
				{
					It->NotifySupplyDelivered(this);
				}
			}
			Destroy();
			return;
		}
		DesiredDir = ToJump.GetSafeNormal();
		DesiredSpeed = Spec.MaxSpeed * (Factions::IsFoe(Faction) ? 0.54f : 0.62f);

		if (AActor* Threat = AcquireTarget())
		{
			if (FireCooldown <= 0.f && FVector::Dist2D(GetActorLocation(), Threat->GetActorLocation()) < Spec.WeaponRange * 0.72f)
			{
				FireAt(Threat);
				FireCooldown = NextFireDelay(1.0f, 1.4f);
			}
		}
	}
	else if (Behavior == EAIBehavior::Patrol || Behavior == EAIBehavior::HoldBase)
	{
		AActor* Threat = (Behavior == EAIBehavior::HoldBase) ? AcquireTarget() : nullptr;
		if (Threat)
		{
			const FVector ToThreat(Threat->GetActorLocation().X - GetActorLocation().X,
			                       Threat->GetActorLocation().Y - GetActorLocation().Y, 0.f);
			const float Dist = ToThreat.Size2D();
			// Stay near the original formation slot while tracking attackers.
			const FVector ToHome(HomeLocation.X - GetActorLocation().X, HomeLocation.Y - GetActorLocation().Y, 0.f);
			if (ToHome.Size2D() > FMath::Max(PatrolRadius * 2.f, DefenseRadius * .6f))
			{
				DesiredDir = ToHome.GetSafeNormal();
				DesiredSpeed = Spec.MaxSpeed * 0.75f;
			}
			else if (ShipLengthCm < 4000.f && Spec.Role != EAITacticalRole::Transport)
			{
				// Light defenders dogfight anything inside the perimeter.
				SteerCombat(Threat, Dt, DesiredDir, DesiredSpeed, StrafeSpeed);
				if (bDestroyed) return;
			}
			else
			{
				DesiredDir = ToThreat.GetSafeNormal();
				DesiredSpeed = FMath::Min(Spec.MaxSpeed * 0.8f, FMath::Max(0.f, Dist - FMath::Max(10000.f, HoldDistance(Threat))) * 0.3f);
			}
			if (FireCooldown <= 0.f && Dist < Spec.WeaponRange &&
				FVector::DotProduct(GetActorForwardVector(), ToThreat.GetSafeNormal()) > FMath::Cos(FMath::DegreesToRadians(35.f)))
			{
				FireAt(Threat);
				FireCooldown = NextFireDelay(0.9f, 1.3f);
			}
		}
		else if (Behavior == EAIBehavior::HoldBase)
		{
			const FVector ToHome(HomeLocation.X - GetActorLocation().X, HomeLocation.Y - GetActorLocation().Y, 0.f);
			if (ToHome.Size2D() > PatrolRadius * 0.85f)
			{
				DesiredDir = ToHome.GetSafeNormal();
				DesiredSpeed = Spec.MaxSpeed * 0.35f;
			}
			else
			{
				DesiredSpeed = 0.f;
			}
		}
		else if (PatrolWaypoints.Num() > 0)
		{
			const FVector Goal = PatrolWaypoints[CurrentWaypointIndex % PatrolWaypoints.Num()];
			const FVector ToGoal(Goal.X - GetActorLocation().X, Goal.Y - GetActorLocation().Y, 0.f);
			if (ToGoal.Size2D() < 4800.f)
			{
				CurrentWaypointIndex = (CurrentWaypointIndex + 1) % PatrolWaypoints.Num();
			}
			DesiredDir = ToGoal.GetSafeNormal();
			DesiredSpeed = Spec.MaxSpeed * 0.72f;
			if (AActor* PatrolThreat = AcquireTarget())
			{
				const float Dist = FVector::Dist2D(GetActorLocation(), PatrolThreat->GetActorLocation());
				if (FireCooldown <= 0.f && Dist < Spec.WeaponRange)
				{
					FireAt(PatrolThreat);
					FireCooldown = NextFireDelay(0.85f, 1.25f);
				}
			}
		}
		else
		{
			PatrolAngle += OrbitDir * (0.20f * Dt);
			const FVector Goal(HomeLocation.X + FMath::Cos(PatrolAngle) * PatrolRadius,
			                   HomeLocation.Y + FMath::Sin(PatrolAngle) * PatrolRadius, 0.f);
			DesiredDir = (Goal - GetActorLocation()).GetSafeNormal();
			DesiredSpeed = Spec.MaxSpeed * 0.45f;
		}

	}
	else if (Behavior == EAIBehavior::RegroupAtOutpost)
	{
		// RS2 Mission 3: enemy reinforcement groups converge across the sector to join
		// the Outpost's 3-waypoint patrol orbit, fighting targets they pass along the way.
		if (PatrolWaypoints.Num() == 0)
		{
			Behavior = EAIBehavior::Combat;
		}
		else
		{
			const FVector Goal = PatrolWaypoints[CurrentWaypointIndex % PatrolWaypoints.Num()];
			const FVector ToGoal(Goal.X - GetActorLocation().X, Goal.Y - GetActorLocation().Y, 0.f);
			if (ToGoal.Size2D() < 5500.f)
			{
				CurrentWaypointIndex = (CurrentWaypointIndex + 1) % PatrolWaypoints.Num();
			}
			DesiredDir = ToGoal.GetSafeNormal();
			DesiredSpeed = Spec.MaxSpeed * 0.86f;

			if (AActor* Threat = AcquireTarget())
			{
				const float Dist = FVector::Dist2D(GetActorLocation(), Threat->GetActorLocation());
				if (FireCooldown <= 0.f && Dist < Spec.WeaponRange)
				{
					FireAt(Threat);
					FireCooldown = NextFireDelay(0.85f, 1.25f);
				}
			}
		}
	}
	else
    {
        SteerCombat(AcquireTarget(), Dt, DesiredDir, DesiredSpeed, StrafeSpeed);
        if (bDestroyed) return;
    }
    if (bIsTransport && TimeSinceHit < 2.2f)
    {
        DesiredDir = DesiredDir.RotateAngleAxis(26.f*FMath::Sin(TimeSinceHit*6), FVector::UpVector);
        TacticalHeight = -1200.f;
        if (auto* FX = GetWorld()->GetSubsystem<UBattleVFX>())
            FX->BayFlare(GetActorLocation(), FLinearColor(1,.48f,.05f), .7f);
    }

    DesiredDir.Z = 0.f;
    AvoidRocks(DesiredDir, DesiredSpeed, Dt);
	if (!DesiredDir.IsNearlyZero())
	{
		const FRotator CurrentRot(0.f, GetActorRotation().Yaw, 0.f);
		const FRotator TargetRot(0.f, DesiredDir.Rotation().Yaw, 0.f);
		const float TurnDiff = FMath::FindDeltaAngleDegrees(CurrentRot.Yaw, TargetRot.Yaw);
		const FRotator NewRot = FMath::RInterpConstantTo(CurrentRot, TargetRot, Dt, TurnRate);
		SetActorRotation(FRotator(0.f, NewRot.Yaw, 0.f));

		const float BankLimit = Spec.Role == EAITacticalRole::Interceptor ? 42.f : ShipLengthCm > 4000 ? 9.f : 26.f;
        VisualBankDeg = FMath::FInterpTo(VisualBankDeg, FMath::Clamp(TurnDiff * 0.55f, -BankLimit, BankLimit), Dt, 5.f);
		HullMesh->SetRelativeRotation(FRotator(0.f, 0.f, VisualBankDeg));
	}

	const float Alignment = FVector::DotProduct(GetActorForwardVector(), DesiredDir);
	FVector Course = GetActorForwardVector() * DesiredSpeed * FMath::Clamp(Alignment, 0.f, 1.f);
	Course += GetActorRightVector() * StrafeSpeed;
	FVector StationPush = FVector::ZeroVector;
	if (Behavior != EAIBehavior::Rammer && Behavior != EAIBehavior::Retreat)
	{
		// Separate independently of aim using the spatial hash grid and 3D vertical clearance
		// so ships at different elevations do not shove each other sideways.
		if (UCombatRegistrySubsystem* Reg = UCombatRegistrySubsystem::Get(GetWorld()))
		{
			TArray<AAIShip*> Nearby;
			const bool bStandoff = KeepsStandoff();
			Reg->QueryShipsNear(GetActorLocation(), ShipLengthCm + FMath::Max(6500.f, bStandoff ? Cfg.StandoffDistance + 11000.f : 0.f), Nearby);
			const FVector MyLoc = GetActorLocation();
			for (AAIShip* Other : Nearby)
			{
				if (!Other || Other == this || Other->bDestroyed || Other->bArriving || Other->bCutsceneShip != bCutsceneShip) continue;
				const FVector Delta = MyLoc - Other->GetActorLocation();
				const float VertClear = FMath::Max(260.f, static_cast<float>(HullHalfExtents.Z + Other->HullHalfExtents.Z) * 1.35f);
				if (FMath::Abs(Delta.Z) > VertClear) continue;
				const float Clearance = 0.55f * (ShipLengthCm + Other->ShipLengthCm) + 360.f;
				const float Depth = Clearance - Delta.Size2D();
				if (Depth > 0.f)
				{
					const FVector Push = Delta.GetSafeNormal2D() * Depth * 1.6f;
					if (Other->IsStationary()) StationPush += Push;
					else Course += Push;
				}
			}
			// Last, so neither steering nor a shove from a wingman carries it into the enemy.
			if (bStandoff)
			{
				for (const AAIShip* Other : Nearby)
				{
					if (Other && Other->Faction != Faction && !Other->bDestroyed && !Other->bEscaped && !Other->bArriving && !Other->bCutsceneShip)
						HoldStandoff(Other, Course);
				}
				if (Factions::IsFoe(Faction))
				{
					const AFighterPawn* Pilot = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0));
					if (Pilot && !Pilot->bDestroyed && !Pilot->IsInCutscene()) HoldStandoff(Pilot, Course);
				}
			}
		}
	}
	Velocity.Z = 0.f;
	Course *= DrivePower;
	Velocity = FMath::VInterpTo(Velocity, Course.GetClampedToMaxSize(FMath::Max(Spec.MaxSpeed, FMath::Abs(DesiredSpeed))) + StationPush, Dt, 3.5f);
	// Animate AI engine plumes with live thrust, strafe, and sprint state.
	if (UBattleVFX* FX = GetWorld()->GetSubsystem<UBattleVFX>())
	{
		const float SafeMax = FMath::Max(1.f, Spec.MaxSpeed);
		const float Power = FMath::Clamp(Velocity.Size2D() / SafeMax, 0.12f, 1.0f);
		const float NormStrafe = FMath::Clamp(StrafeSpeed / SafeMax, -1.f, 1.f);
		bSprint |= Behavior == EAIBehavior::Retreat || bClearToJump;
		FX->Throttle(HullMesh, Power, bSprint, NormStrafe);
	}
	// Keep navigation in XY. Space friendly and hostile formations across natural
	// altitude bands while preserving organic per-ship vertical drift.
	FormationTime += Dt;
	const float Span = Cfg.FormationAltitude * FMath::Clamp(3200.f / ShipLengthCm, Cfg.AIMinElevationSpanRatio, 1.0f);
	const float FactionBias = (Faction == EShipFaction::Katuri) ? Cfg.FriendlyElevationBias : Cfg.EnemyElevationBias;
	const float Wave = 0.52f * FMath::Sin(FormationPhase)
		+ 0.18f * FMath::Sin(FormationPhase * 3.f + FormationTime * 0.43f);
	float Height = TacticalHeight.Get(Span*(FactionBias+Wave));
    using Role = EAITacticalRole;
    if ((ShipLengthCm < 3000 || bIsTransport) && Spec.Role != Role::LaserKiter && !bSprint)
    {
        if (auto* Registry = UCombatRegistrySubsystem::Get(GetWorld()))
            for (const auto& Ref : Registry->GetBeams())
            {
                if (!Ref.IsValid() || Ref->SourceFaction == Faction) continue;
                const FVector Closest = FMath::ClosestPointOnSegment(GetActorLocation(), Ref->GetActorLocation(), Ref->GetBeamEnd());
                if (FVector::Dist2D(Closest,GetActorLocation()) < 3800 && FMath::Abs(Closest.Z-GetActorLocation().Z) < 450)
                {
                    if (EvasionTimer <= 0) EvadeZ = Closest.Z + (Closest.Z > 0 ? -1600 : 1600);
                    EvasionTimer = 1.6f;
                    break;
                }
            }
        if (EvasionTimer > 0) Height = EvadeZ;
    }
    Height = bCutsceneShip ? 0.f : FMath::Clamp(Height,-Span,Span);
    const double MaxVertSpeed = Cfg.AIVerticalMaxSpeed/1100. *
        (Spec.Role == Role::CapitalLine || bIsCarrier ? 650 : Spec.Role == Role::Bomber || Spec.Role == Role::LaserKiter ? 1500 : 2200);
    Velocity.Z = FMath::Clamp((Height - GetActorLocation().Z) * 2.8, -MaxVertSpeed, MaxVertSpeed);
    HoldOffRocks();
    AceRoll = FMath::Max(0.f, AceRoll - Dt);
    HullMesh->SetRelativeRotation(FRotator(Velocity.Z*.004, 0, VisualBankDeg + 360.f*FMath::SmoothStep(0.f, .7f, AceRoll)*OrbitDir));
    AddActorWorldOffset(Velocity * Dt, false);
}

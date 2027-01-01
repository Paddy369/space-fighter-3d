#include "AIShip.h"
#include "FlightCombat.h"
#include "GameConfig.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "FighterPawn.h"
#include "FighterProjectile.h"
#include "BattleAudio.h"
#include "BattleVFX.h"
#include "GameFramework/DamageType.h"
#include "Kismet/GameplayStatics.h"
#include "MissionOneDirector.h"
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
	const bool bHostileSide = (Faction == EShipFaction::Terran);
	Spec.MaxSpeed *= bHostileSide ? Cfg.EnemySpeedMultiplier : Cfg.AllySpeedMultiplier;
	Spec.WeaponDamage *= bHostileSide ? Cfg.EnemyDamageMultiplier : Cfg.AllyDamageMultiplier;
	const float RateMult = FMath::Max(0.1f, bHostileSide ? Cfg.EnemyFireRateMultiplier : Cfg.AllyFireRateMultiplier);
	if (ShipKey != TEXT("twinboom"))
	{
		Spec.FireInterval = FMath::Max(0.04f, Spec.FireInterval / RateMult);
	}

	DisplayName = Callsign.IsEmpty() ? Spec.DisplayName : Callsign;
	MaxShield = Spec.MaxShield;
	MaxHull = Spec.MaxHull;
	CurrentShield = MaxShield;
	CurrentHull = MaxHull;
	bDestroyed = false;
	bEscaped = false;

	PatrolAngle = FMath::FRandRange(0.f, 2.f * PI);
	OrbitDir = FMath::RandBool() ? 1.f : -1.f;
	// RS2 adds +40 ticks (1.6s) initial mount warmup so newly warped-in ships do not insta-fire.
	FireCooldown = 1.6f + FMath::FRandRange(0.2f, FMath::Max(0.4f, ShipKey == TEXT("twinboom") ? 1.9f : Spec.FireInterval));
	bLastHitByPlayer = false;
	CurrentWaypointIndex = 0;
	DamageSmokeTimer = FMath::FRandRange(0.35f, 0.85f);
	ContactDamageCooldown = 0.f;

	if (UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, *Spec.MeshPath))
	{
		HullMesh->SetStaticMesh(Mesh);
		FShipCatalog::ApplyFinishes(HullMesh);
		// Compress capital ship lengths in tactical space, including collision and sockets.
		const float Length = FMath::Max(900.f, static_cast<float>(Mesh->GetBoundingBox().GetSize().X));
		const float Compressed = FMath::Min(Length, Cfg.CapitalCompressStart + (Length - Cfg.CapitalCompressStart) * Cfg.CapitalCompressSlope);
		ShipLengthCm = Compressed * Spec.ModelScale * Cfg.GlobalShipScale;
		HullMesh->SetRelativeScale3D(FVector(ShipLengthCm / Length));
	}

	NextWeaponIndex = 0;
	WeaponSockets.Empty();
	BaySockets.Empty();
	for (const FName SName : HullMesh->GetAllSocketNames())
	{
		const FString Label = SName.ToString();
		if (Label.StartsWith(TEXT("Weapon_")))
		{
			WeaponSockets.Add(SName);
		}
		else if (Label.StartsWith(TEXT("Bay_")))
		{
			BaySockets.Add(SName);
		}
	}

	bIsCarrier = (InShipKey == FName(TEXT("chrysalis")) || InShipKey == FName(TEXT("calyx")) || InShipKey == FName(TEXT("haven")));
	bIsTransport = (InShipKey == FName(TEXT("atlas")) || InShipKey == FName(TEXT("nymph")));
	CarrierLaunchTimer = FMath::FRandRange(5.5f, 8.5f);
	CarrierLaunchRemaining = (InShipKey == FName(TEXT("chrysalis")) || InShipKey == FName(TEXT("haven"))) ? 6 : 4;
	NextBayIndex = 0;

	if (Spec.MaxSpeed <= 1.f)
	{
		Behavior = EAIBehavior::StationaryOutpost;
	}

	FVector Loc = GetActorLocation();
	FormationPhase = FMath::Fmod(Loc.X * .00073 + Loc.Y * .00113 + PatrolAngle, 2.0 * PI);
	Loc.Z = IsStationary() ? 0.f : FMath::Clamp(Loc.Z, -double(FlightCombat::GetFormationAltitude()), double(FlightCombat::GetFormationAltitude()));
	SetActorLocation(Loc);

	AttachExhaust();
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
	HullMesh->SetVisibility(false, true);
	HullMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	ASpaceEffectActor::SpawnExplosion(GetWorld(), GetActorLocation(), Spec.ExplosionScale);

	if (bSplashEnemies)
	{
		const FVector MyLoc = GetActorLocation();
		for (TActorIterator<AAIShip> It(GetWorld()); It; ++It)
		{
			if (*It == this || It->bDestroyed || It->Faction == Faction) continue;
			if (FVector::Dist2D(MyLoc, It->GetActorLocation()) < 11000.f)
			{
				UGameplayStatics::ApplyDamage(*It, 1600.f, nullptr, this, UDamageType::StaticClass());
			}
		}
	}

	if (TActorIterator<AMissionOneDirector> It(GetWorld()); It)
	{
		It->NotifyShipDestroyed(this);
	}
	SetLifeSpan(0.05f);
}

float AAIShip::TakeDamage(float DamageAmount, const FDamageEvent& DamageEvent,
                          AController* EventInstigator, AActor* DamageCauser)
{
	const float Applied = Super::TakeDamage(DamageAmount, DamageEvent, EventInstigator, DamageCauser);
	if (bDestroyed || DamageAmount <= 0.f) return 0.f;

	TimeSinceHit = 0.f;
	if (DamageCauser && (Cast<AFighterPawn>(DamageCauser) || Cast<AFighterPawn>(DamageCauser->GetOwner())))
	{
		bLastHitByPlayer = true;
	}
	float Remainder = DamageAmount * IncomingDamageMultiplier;

	if (CurrentShield > 0.f)
	{
		const float Absorbed = FMath::Min(CurrentShield, Remainder);
		CurrentShield -= Absorbed;
		Remainder -= Absorbed;
		ASpaceEffectActor::SpawnShieldRipple(GetWorld(), GetActorLocation(),
		                                     FShipCatalog::FactionAccent(Faction),
		                                     FMath::Clamp(ShipLengthCm / 1500.f, 0.8f, 5.2f), this, DamageCauser);
	}
	if (Remainder > 0.f)
	{
		CurrentHull = FMath::Max(0.f, CurrentHull - Remainder);
		UBattleAudio::Play(GetWorld(), TEXT("HullHit"), GetActorLocation(), 0.22f, 0.12f);
	}
	if (CurrentHull <= 0.f)
	{
		ForceExplode(Spec.bIsRammer);
	}
	return Applied;
}

AActor* AAIShip::AcquireTarget() const
{
	const FVector MyLoc = GetActorLocation();
	AActor* Best = nullptr;
	float BestScore = TNumericLimits<float>::Max();

	for (TActorIterator<AAIShip> It(GetWorld()); It; ++It)
	{
		if (It->bDestroyed || It->bEscaped || It->bArriving || It->Faction == Faction || It->bCutsceneShip != bCutsceneShip) continue;
		float Dist = FVector::Dist2D(MyLoc, It->GetActorLocation());
		const bool bInRange = Dist <= Spec.WeaponRange;
		if (Behavior == EAIBehavior::HoldBase && Dist > DefenseRadius) continue;
		if (Behavior == EAIBehavior::EscortToJump && Dist > 18000.f) continue;
		if (Behavior == EAIBehavior::TransportRun && Dist > Spec.WeaponRange * 0.72f) continue;

		if (Behavior == EAIBehavior::Rammer && It->GetShipLengthCm() > 5000.f)
		{
			Dist *= 0.30f;
		}
		else if (Faction == EShipFaction::Terran && It->bIsTransport)
		{
			Dist *= 0.80f;
		}
		else if (Faction == EShipFaction::Terran && It->bIsAlliedObjective)
		{
			Dist *= 0.88f;
		}
		if (bInRange) Dist *= 0.5f;
		if (Dist < BestScore)
		{
			BestScore = Dist;
			Best = *It;
		}
	}

	if (Faction == EShipFaction::Terran && !bCutsceneShip)
	{
		if (AFighterPawn* Player = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0)))
		{
			if (!Player->bDestroyed && !Player->IsInCutscene())
			{
				const float Range = FVector::Dist2D(MyLoc, Player->GetActorLocation());
				const float Dist = Range * (Range <= Spec.WeaponRange ? 0.55f : 1.1f);
				if (Dist < BestScore)
				{
					Best = Player;
				}
			}
		}
	}
	return Best;
}

void AAIShip::FireAt(AActor* Target)
{
	if (!Target || !GetWorld() || Spec.WeaponDamage <= 0.f) return;

	const FVector TargetLoc = Target->GetActorLocation();
	// RS2 speed calibration (1150 cm/s per RS2 unit @ 25 Hz):
	//   Grade 1 straight pulse:  Terran 7 (8050),  Katuri 10 (11500)
	//   Grade 2 boomerang seeker: Terran 6 (6900), Katuri 9  (10350)  -- strictly slower than Grade 1
	//   Grade 3 straight turret: 12 (13800)
	//   Grade 4 guided rocket:   Terran 7 (8050),  Katuri 8  (9200)
	const FSpaceGameConfig& Cfg = FSpaceGameConfig::Get();
	auto ClassifyMount = [this, &Cfg](int32 SocketIdx, EFlightRound& OutRound, FLinearColor& OutColor,
	                                  float& OutSpeed, FName& OutCue)
	{
		OutRound = EFlightRound::Plasma;
		OutColor = FShipCatalog::FactionBolt(Faction);
		OutSpeed = Cfg.CapitalTurretSpeed;
		OutCue = TEXT("Cannon");

		if (ShipKey == TEXT("dart") || ShipKey == TEXT("kestrel"))
		{
			OutRound = EFlightRound::Pulse;
			OutColor = FLinearColor(0.012f, 0.84f, 0.035f);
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
			OutColor = FLinearColor(0.06f, 0.90f, 0.18f);
			OutSpeed = Cfg.TerranSeekerSpeed;
			OutCue = TEXT("Seeker");
		}
		else if (ShipKey == TEXT("mite") || ShipKey == TEXT("sickle"))
		{
			OutRound = EFlightRound::Seeker;
			OutColor = FLinearColor(1.0f, 0.26f, 0.12f);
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
		else if (ShipLengthCm > 3500.f || ShipKey == TEXT("outpost") || ShipKey == TEXT("citadel"))
		{
			OutRound = EFlightRound::Plasma;
			OutColor = Faction == EShipFaction::Katuri
				? FLinearColor(0.06f, 0.28f, 1.0f)
				: FLinearColor(1.0f, 0.08f, 0.02f);
			OutSpeed = Cfg.CapitalTurretSpeed;
			OutCue = TEXT("Ion");
		}
	};

	FVector TargetVelocity = FVector::ZeroVector;
	if (const AAIShip* Ship = Cast<AAIShip>(Target)) TargetVelocity = Ship->GetVelocityVector();
	if (const AFighterPawn* Player = Cast<AFighterPawn>(Target)) TargetVelocity = Player->GetVelocityVector();

	if (ShipKey == TEXT("twinboom"))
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

		ASpaceEffectActor::SpawnMuzzleFlash(GetWorld(), Origin + Dir * 90.f, Dir, Color,
		                                    ShipLengthCm > 4500.f ? 1.35f : 0.85f);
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
			                     Cue == TEXT("Ion") ? EShotStyle::Ion : EShotStyle::Cannon);
			Bolt->ConfigureRound(Round, Target);
		}
	};

	if (WeaponSockets.Num() > 0)
	{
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
	return ShipKey == TEXT("twinboom") ? Spec.FireInterval : Spec.FireInterval * FMath::FRandRange(Low, High);
}

void AAIShip::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (bDestroyed || bEscaped || bArriving) return;

	const float Dt = FMath::Min(DeltaTime, 0.05f);
	TimeSinceHit += Dt;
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

	// RS2 C12: opposing hulls exchange contact damage on overlap (with brief cooldown).
	if (!bCutsceneShip && ContactDamageCooldown <= 0.f && Spec.ContactDamage > 0.f)
	{
		const FVector MyLoc = GetActorLocation();
		const float MyRad = ShipLengthCm * 0.42f;
		if (Faction == EShipFaction::Terran)
		{
			if (AFighterPawn* Player = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0)))
			{
				if (!Player->bDestroyed && !Player->IsInCutscene())
				{
					const float Dist = FVector::Dist(MyLoc, Player->GetActorLocation());
					if (Dist < MyRad + 720.f)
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
		for (TActorIterator<AAIShip> It(GetWorld()); It; ++It)
		{
			if (*It == this || It->bDestroyed || It->bEscaped || It->bArriving || It->bCutsceneShip || It->Faction == Faction) continue;
			const float Combined = MyRad + It->ShipLengthCm * 0.42f;
			if (FVector::Dist(MyLoc, It->GetActorLocation()) < Combined)
			{
				ContactDamageCooldown = 1.0f;
				It->ContactDamageCooldown = 1.0f;
				const float MyDmg = Spec.ContactDamage;
				const float TheirDmg = It->Spec.ContactDamage;
				UGameplayStatics::ApplyDamage(*It, MyDmg, nullptr, this, UDamageType::StaticClass());
				UGameplayStatics::ApplyDamage(this, TheirDmg, nullptr, *It, UDamageType::StaticClass());
				if (bDestroyed) return;
				break;
			}
		}
	}

	const FSpaceGameConfig& Cfg = FSpaceGameConfig::Get();
	if (!bCutsceneShip && TimeSinceHit >= Cfg.AIShieldRegenDelay && CurrentShield < MaxShield)
	{
		CurrentShield = FMath::Min(MaxShield, CurrentShield + Cfg.AIShieldRegenPerSec * Dt);
	}

	// Active carriers periodically launch interceptors from Bay_* sockets.
	if (bIsCarrier && !bCutsceneShip && CarrierLaunchRemaining > 0 && Behavior != EAIBehavior::Retreat)
	{
		CarrierLaunchTimer -= Dt;
		if (CarrierLaunchTimer <= 0.f)
		{
			CarrierLaunchTimer = Cfg.CarrierLaunchInterval;
			int32 FactionAlive = 0;
			for (TActorIterator<AAIShip> It(GetWorld()); It; ++It)
			{
				if (!It->bDestroyed && !It->bEscaped && !It->bCutsceneShip && It->Faction == Faction)
				{
					FactionAlive++;
				}
			}
			if (FactionAlive < 14)
			{
				FVector SpawnLoc = GetActorLocation() + GetActorRightVector() * (OrbitDir * 2400.f);
				if (BaySockets.Num() > 0)
				{
					const FName BayName = BaySockets[NextBayIndex % BaySockets.Num()];
					NextBayIndex++;
					SpawnLoc = HullMesh->GetSocketTransform(BayName, RTS_World).GetLocation();
				}
				const FName CraftKey = (Faction == EShipFaction::Katuri)
					? (FMath::RandBool() ? FName(TEXT("mite")) : FName(TEXT("scarab")))
					: (FMath::RandBool() ? FName(TEXT("dart")) : FName(TEXT("kestrel")));
				if (TActorIterator<AMissionOneDirector> DirIt(GetWorld()); DirIt)
				{
					DirIt->SpawnCarrierCraft(this, CraftKey, SpawnLoc, GetActorRotation());
					CarrierLaunchRemaining--;
				}
			}
		}
	}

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

	float StrafeSpeed = 0.f;
	FVector DesiredDir = GetActorForwardVector();
	DesiredDir.Z = 0.f;
	float DesiredSpeed = Spec.MaxSpeed;

	if (Behavior == EAIBehavior::Retreat)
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
		DesiredSpeed = bClearToJump ? 3200.f : FMath::Clamp(Spec.MaxSpeed, 1250.f, 1600.f);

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
			const FLinearColor FlashCol = (Faction == EShipFaction::Terran)
				? FLinearColor(1.0f, 0.42f, 0.18f)
				: FLinearColor(0.32f, 0.96f, 0.86f);
			ASpaceEffectActor::SpawnWarpFlash(GetWorld(), GetActorLocation(), FlashCol,
			                                  FMath::Clamp(ShipLengthCm / 1800.f, 1.2f, 3.8f));
			if (TActorIterator<AMissionOneDirector> It(GetWorld()); It)
			{
				if (Faction == EShipFaction::Terran)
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
		DesiredSpeed = Spec.MaxSpeed * (Faction == EShipFaction::Terran ? 0.54f : 0.62f);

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
			DesiredDir = ToThreat.GetSafeNormal();
			DesiredSpeed = FMath::Min(Spec.MaxSpeed * 0.5f, FMath::Max(0.f, Dist - 10000.f) * 0.3f);
			if (FVector::Dist2D(HomeLocation, GetActorLocation()) > PatrolRadius) DesiredSpeed = 0.f;
			if (FireCooldown <= 0.f && Dist < Spec.WeaponRange &&
				FVector::DotProduct(GetActorForwardVector(), DesiredDir) > FMath::Cos(FMath::DegreesToRadians(35.f)))
			{
				FireAt(Threat);
				FireCooldown = NextFireDelay(0.9f, 1.3f);
			}
		}
		else if (Behavior == EAIBehavior::HoldBase)
		{
			DesiredSpeed = 0.f;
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
				if (Dist < 9500.f)
				{
					// Engaged closely en route — break to fight.
					Behavior = EAIBehavior::Combat;
				}
				else if (FireCooldown <= 0.f && Dist < Spec.WeaponRange)
				{
					FireAt(Threat);
					FireCooldown = NextFireDelay(0.85f, 1.25f);
				}
			}
		}
	}
	else
	{
		AActor* Target = AcquireTarget();
		if (Target)
		{
			const FVector ToTarget(Target->GetActorLocation().X - GetActorLocation().X,
			                       Target->GetActorLocation().Y - GetActorLocation().Y, 0.f);
			const float Dist = ToTarget.Size2D();
			DesiredDir = ToTarget.GetSafeNormal();

			if (Behavior == EAIBehavior::Rammer)
			{
				DesiredSpeed = Spec.MaxSpeed * 1.4f;
				if (Dist < FMath::Max(2200.f, ShipLengthCm * 1.25f))
				{
					ForceExplode(true);
					return;
				}
			}
			else
			{
				// Brake into firing range. Back away facing the opponent instead of
				// repeatedly resetting a break-off timer while inside the turn circle.
				const float Standoff = Spec.WeaponRange * (ShipLengthCm > 3500.f ? 0.58f : 0.34f);
				DesiredSpeed *= FMath::Clamp((Dist - Standoff) / 5500.f, -0.55f, 1.f);

				if (ShipLengthCm < 3500.f && Dist < Spec.WeaponRange)
				{
					const float Blend = 1.f - FMath::Clamp(FMath::Abs(DesiredSpeed) / Spec.MaxSpeed, 0.f, 1.f);
					StrafeSpeed = OrbitDir * Spec.MaxSpeed * 0.55f * Blend;
				}

				const float Align = FVector::DotProduct(GetActorForwardVector(), ToTarget.GetSafeNormal());
				if (FireCooldown <= 0.f && Dist < Spec.WeaponRange && (ShipLengthCm > 3500.f || Align > 0.87f))
				{
					FireAt(Target);
					FireCooldown = NextFireDelay(0.85f, 1.3f);
				}
			}
		}
		else
		{
			DesiredDir = FVector(HomeLocation.X - GetActorLocation().X, HomeLocation.Y - GetActorLocation().Y, 0.f).GetSafeNormal();
			DesiredSpeed = 0.f;
		}
	}

	DesiredDir.Z = 0.f;
	if (!DesiredDir.IsNearlyZero())
	{
		const FRotator CurrentRot(0.f, GetActorRotation().Yaw, 0.f);
		const FRotator TargetRot(0.f, DesiredDir.Rotation().Yaw, 0.f);
		const float TurnDiff = FMath::FindDeltaAngleDegrees(CurrentRot.Yaw, TargetRot.Yaw);
		const FRotator NewRot = FMath::RInterpConstantTo(CurrentRot, TargetRot, Dt, Spec.TurnRateDeg);
		SetActorRotation(FRotator(0.f, NewRot.Yaw, 0.f));

		VisualBankDeg = FMath::FInterpTo(VisualBankDeg, FMath::Clamp(TurnDiff * 0.55f, -26.f, 26.f), Dt, 5.f);
		HullMesh->SetRelativeRotation(FRotator(0.f, 0.f, VisualBankDeg));
	}

	const float Alignment = FVector::DotProduct(GetActorForwardVector(), DesiredDir);
	FVector Course = GetActorForwardVector() * DesiredSpeed * FMath::Clamp(Alignment, 0.f, 1.f);
	Course += GetActorRightVector() * StrafeSpeed;
	if (Behavior != EAIBehavior::Rammer && Behavior != EAIBehavior::Retreat)
	{
		// Separate independently of aim, so avoidance cannot turn guns away.
		for (TActorIterator<AAIShip> It(GetWorld()); It; ++It)
		{
			if (*It == this || It->bDestroyed || It->bArriving || It->bCutsceneShip != bCutsceneShip) continue;
			const FVector Delta = GetActorLocation() - It->GetActorLocation();
			const float Clearance = 0.55f * (ShipLengthCm + It->ShipLengthCm) + 360.f;
			const float Depth = Clearance - Delta.Size2D();
			if (Depth > 0.f) Course += Delta.GetSafeNormal2D() * Depth * 1.6f;
		}
	}
	Velocity.Z = 0.f;
	Velocity = FMath::VInterpTo(Velocity, Course.GetClampedToMaxSize(FMath::Max(Spec.MaxSpeed, FMath::Abs(DesiredSpeed))), Dt, 3.5f);
	// Keep navigation in XY. Space friendly and hostile formations across natural
	// altitude bands while preserving organic per-ship vertical drift.
	FormationTime += Dt;
	const float Span = Cfg.FormationAltitude * FMath::Clamp(3200.f / ShipLengthCm, Cfg.AIMinElevationSpanRatio, 1.0f);
	const float FactionBias = (Faction == EShipFaction::Katuri) ? Cfg.FriendlyElevationBias : Cfg.EnemyElevationBias;
	const float Wave = 0.52f * FMath::Sin(FormationPhase)
		+ 0.18f * FMath::Sin(FormationPhase * 3.f + FormationTime * 0.43f);
	const float Height = bCutsceneShip ? 0.f : FMath::Clamp(Span * (FactionBias + Wave), -Span, Span);
	const double MaxVertSpeed = static_cast<double>(Cfg.AIVerticalMaxSpeed);
	Velocity.Z = FMath::Clamp((Height - GetActorLocation().Z) * 1.8, -MaxVertSpeed, MaxVertSpeed);
	AddActorWorldOffset(Velocity * Dt, false);
}

#include "FighterProjectile.h"
#include "TimerManager.h"
#include "FlightCombat.h"

#include "AIShip.h"
#include "BattleAudio.h"
#include "BattleVFX.h"
#include "CombatRegistry.h"
#include "Components/AudioComponent.h"
#include "Engine/World.h"
#include "Components/PointLightComponent.h"
#include "Components/SphereComponent.h"
#include "Components/StaticMeshComponent.h"
#include "EngineUtils.h"
#include "FighterPawn.h"
#include "MissionOneDirector.h"
#include "GameConfig.h"
#include "GameFramework/DamageType.h"
#include "GameFramework/ProjectileMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "SpaceEffectActor.h"

AFighterProjectile::AFighterProjectile()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;
	InitialLifeSpan = 3.2f;

	Collision = CreateDefaultSubobject<USphereComponent>(TEXT("Collision"));
	Collision->InitSphereRadius(95.f);
	Collision->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Collision->SetCollisionObjectType(ECC_WorldDynamic);
	Collision->SetCollisionResponseToAllChannels(ECR_Ignore);
	Collision->SetNotifyRigidBodyCollision(true);
	Collision->SetGenerateOverlapEvents(false);
	Collision->OnComponentHit.AddDynamic(this, &AFighterProjectile::HandleHit);
	RootComponent = Collision;

	BoltLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("BoltLight"));
	BoltLight->SetupAttachment(Collision);
	BoltLight->SetIntensity(0.f);
	BoltLight->SetAttenuationRadius(1700.f);
	BoltLight->SetCastShadows(false);
	BoltLight->SetLightColor(ActiveColor);

	Movement = CreateDefaultSubobject<UProjectileMovementComponent>(TEXT("Movement"));
	Movement->UpdatedComponent = Collision;
	Movement->InitialSpeed = 22000.f;
	Movement->MaxSpeed = 32000.f;
	Movement->ProjectileGravityScale = 0.f;
	Movement->bRotationFollowsVelocity = true;
	Movement->bShouldBounce = false;
}

void AFighterProjectile::SetBeamAudio(UAudioComponent* InAudio)
{
	BeamAudio = InAudio;
}

float AFighterProjectile::GetCollisionRadius() const
{
	return Collision ? Collision->GetScaledSphereRadius() : 95.f;
}

FVector AFighterProjectile::GetVelocity2D() const
{
	if (!Movement) return FVector::ZeroVector;
	return FVector(Movement->Velocity.X, Movement->Velocity.Y, 0.f);
}

bool AFighterProjectile::IsGuidanceTargetAlive(const AActor* Target)
{
	if (!Target || Target->IsActorBeingDestroyed()) return false;
	if (const AAIShip* Ship = Cast<AAIShip>(Target))
	{
		return !Ship->bDestroyed && !Ship->bEscaped && !Ship->bArriving;
	}
	if (const AFighterPawn* Pawn = Cast<AFighterPawn>(Target))
	{
		return !Pawn->bDestroyed && !Pawn->IsInCutscene();
	}
	return true;
}

bool AFighterProjectile::CanIntercept(const AFighterProjectile* Other) const
{
	if (!Other || Other == this || bConsumed || Other->bConsumed) return false;
	if (Style == EShotStyle::TwinLaser || Other->Style == EShotStyle::TwinLaser) return false;
	if (SourceFaction == Other->SourceFaction) return false;
	const bool bThisPlayer = bPlayerOwned;
	const bool bOtherPlayer = Other->bPlayerOwned;
	return bThisPlayer != bOtherPlayer;
}

void AFighterProjectile::ResolveInterception(AFighterProjectile* Other, const FVector& ImpactLoc)
{
	if (!CanIntercept(Other)) return;

	bConsumed = true;
	Other->bConsumed = true;

	if (Collision) Collision->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	if (Other->Collision) Other->Collision->SetCollisionEnabled(ECollisionEnabled::NoCollision);

	ASpaceEffectActor::SpawnHitSpark(GetWorld(), ImpactLoc, FLinearColor(1.0f, 0.92f, 0.42f), 1.9f);
	UBattleAudio::Play(GetWorld(), TEXT("Intercept"), ImpactLoc, 0.28f, 0.08f);

	if (TActorIterator<AMissionOneDirector> It(GetWorld()); It && !It->IsCutsceneActive())
	{
		It->AddPickupScore(50);
		It->AddFloat(ImpactLoc, TEXT("INTERCEPT  +50"), FLinearColor(.25f, .9f, 1.f));
	}

	Other->Destroy();
	Destroy();
}

void AFighterProjectile::InitProjectile(AActor* InOwner,
                                        const FVector& InitialVelocity,
                                        const FLinearColor& BoltColor,
                                        EShipFaction InFaction,
                                        float InDamage,
                                        float BoltScale, EShotStyle ShotStyle)
{
	SetOwner(InOwner);
	ActiveColor = BoltColor;
	Style = ShotStyle;
	SourceFaction = InFaction;
	Damage = InDamage;
	bPlayerOwned = (Cast<AFighterPawn>(InOwner) != nullptr);
	bConsumed = false;

	const EShipFaction Enemy = InFaction == EShipFaction::Katuri ? EShipFaction::Terran : EShipFaction::Katuri;
	Collision->SetCollisionResponseToAllChannels(ECR_Ignore);
	Collision->SetCollisionResponseToChannel(FlightCombat::RockChannel(), ECR_Block);
	if (bPlayerOwned)
	{
		Collision->SetCollisionObjectType(FlightCombat::PlayerRoundChannel());
		Collision->SetCollisionResponseToChannel(FlightCombat::HullChannel(Enemy), ECR_Block);
		Collision->SetCollisionResponseToChannel(FlightCombat::HostileRoundChannel(), ECR_Block);
		SetLifeSpan(2.15f);
	}
	else if (InFaction == EShipFaction::Terran)
	{
		Collision->SetCollisionObjectType(FlightCombat::HostileRoundChannel());
		Collision->SetCollisionResponseToChannel(FlightCombat::HullChannel(Enemy), ECR_Block);
		Collision->SetCollisionResponseToChannel(FlightCombat::PlayerRoundChannel(), ECR_Block);
		if (UCombatRegistrySubsystem* Reg = UCombatRegistrySubsystem::Get(GetWorld()))
		{
			Reg->RegisterHostileRound(this);
		}
	}
	else
	{
		Collision->SetCollisionObjectType(ECC_WorldDynamic);
		Collision->SetCollisionResponseToChannel(FlightCombat::HullChannel(Enemy), ECR_Block);
	}

	Collision->SetSphereRadius(95.f * FMath::Clamp(BoltScale, 0.7f, 2.2f));
	// Avoid dynamic point light storms in 50+ ship battles: only heavy player salvos cast dynamic bounce light.
	BoltLight->SetLightColor(ActiveColor, false);
	BoltLight->SetIntensity((bPlayerOwned && ShotStyle == EShotStyle::Salvo) ? 16000.f * BoltScale : 0.f);

	NominalSpeed = FMath::Max(100.f, InitialVelocity.Size());
	RocketYawDeg = InitialVelocity.Rotation().Yaw;
	PrevLocation = GetActorLocation();

	if (Movement)
	{
		Movement->MaxSpeed = FMath::Max(32000.f, NominalSpeed * 1.5f);
		Movement->Velocity = InitialVelocity;
	}
	SetActorRotation(InitialVelocity.Rotation());

	if (UBattleVFX* FX = GetWorld()->GetSubsystem<UBattleVFX>())
	{
		FX->TraceRound(this, BoltColor, BoltScale);
	}
	if (bPlayerOwned || InFaction == EShipFaction::Terran)
	{
		SetActorTickEnabled(true);
	}
}

void AFighterProjectile::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (UCombatRegistrySubsystem* Reg = UCombatRegistrySubsystem::Get(GetWorld()))
	{
		Reg->UnregisterHostileRound(this);
	}
	Super::EndPlay(EndPlayReason);
}

void AFighterProjectile::InitTwinBeam(UStaticMeshComponent& Hull, FName Socket, FVector Direction,
                                      FLinearColor Color, float DamagePerSecond)
{
	BeamHull = &Hull;
    if (auto* Reg = UCombatRegistrySubsystem::Get(GetWorld())) Reg->RegisterBeam(this);
	BeamSocket = Socket;
	AActor* Shooter = GetOwner();
	EShipFaction BeamFaction = EShipFaction::Terran;
	if (const AFighterPawn* Pilot = Cast<AFighterPawn>(Shooter)) BeamFaction = Pilot->GetFaction();
	else if (const AAIShip* Ship = Cast<AAIShip>(Shooter)) BeamFaction = Ship->Faction;
	LocalBeamDir = Shooter->GetActorQuat().UnrotateVector(Direction);
	AddTickPrerequisiteActor(Shooter);
	InitProjectile(Shooter, Direction, Color, BeamFaction, DamagePerSecond, 1.25f, EShotStyle::TwinLaser);
    SetLifeSpan(0.f); // Override the short pilot projectile lifetime after initialization.
	Movement->StopMovementImmediately();
	Movement->Deactivate();
    SetActorTickEnabled(true);
	Collision->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	UpdateTwinBeam(0.f);
}

void AFighterProjectile::UpdateTwinBeam(float Dt)
{
	AActor* Shooter = GetOwner();
	const AFighterPawn* Pilot = Cast<AFighterPawn>(Shooter);
	if (!IsValid(Shooter) || !BeamHull.IsValid() || Shooter->IsHidden() ||
	    (Pilot && (Pilot->bDestroyed || !Pilot->HasTwinLaser())) ||
	    (!Pilot && !IsGuidanceTargetAlive(Shooter)))
	{
		Destroy();
		return;
	}

	const FVector Tip = BeamHull->GetSocketLocation(BeamSocket);
	FVector Dir = Shooter->GetActorQuat().RotateVector(LocalBeamDir);
	if (const AAIShip* Gunner = Cast<AAIShip>(Shooter))
	{
		// Bend each arm toward a dodging target, on top of the hull's own sweep.
		const AActor* Prey = Gunner->GetCombatTarget();
		if (Prey && IsGuidanceTargetAlive(Prey))
		{
			const FVector Nose = Shooter->GetActorForwardVector();
			const FVector Arm = Tip - Shooter->GetActorLocation();
			const FVector Lateral = Arm - Nose * FVector::DotProduct(Arm, Nose);
			const FVector Wanted = (Prey->GetActorLocation() + Lateral * .28 - Tip).GetSafeNormal();
			const double Gap = FMath::Acos(FMath::Clamp(FVector::DotProduct(Dir, Wanted), -1., 1.));
			const double Turn = FMath::DegreesToRadians(FSpaceGameConfig::Get().TwinLaserTrackingDeg) * Dt;
			// The mounts cannot fire outside a 45 degree forward cone.
			if (Gap > 1e-4 && Turn > 0. && FVector::DotProduct(Wanted, Nose) > .7)
			{
				Dir = FQuat::Slerp(FQuat::Identity, FQuat::FindBetweenNormals(Dir, Wanted), FMath::Min(1., Turn / Gap)).RotateVector(Dir);
				LocalBeamDir = Shooter->GetActorQuat().UnrotateVector(Dir);
			}
		}
	}
	SetActorLocationAndRotation(Tip, Dir.Rotation());
	if (UAudioComponent* Audio = BeamAudio.Get())
	{
		UBattleAudio::UpdateTwinBeamAudio(Audio, Tip, Pilot != nullptr);
	}
	const float BeamRange = FlightCombat::GetTwinLaserRange();
	const float BeamDuration = FlightCombat::GetTwinLaserDuration();
	BeamEnd = Tip + Dir * BeamRange;
	const EShipFaction TargetFaction = SourceFaction == EShipFaction::Katuri ? EShipFaction::Terran : EShipFaction::Katuri;
	FHitResult Hit;
	FCollisionObjectQueryParams Objects;
	Objects.AddObjectTypesToQuery(FlightCombat::HullChannel(TargetFaction));
	Objects.AddObjectTypesToQuery(FlightCombat::RockChannel());
	FCollisionQueryParams Query(SCENE_QUERY_STAT(TwinBeam), false, Shooter);
	GetWorld()->SweepSingleByObjectType(Hit, Tip, BeamEnd, FQuat::Identity, Objects,
	                                    FCollisionShape::MakeSphere(75.f), Query);
	AActor* Victim = Hit.GetActor();
    bBeamHitting = Victim != nullptr;
	if (Victim != BeamVictim.Get())
	{
		BeamVictim = Victim;
		BeamDamageTime = 0.f;
	}
	const float Step = FMath::Min(Dt, BeamDuration - BeamTime);
	BeamTime += Step;
	if (Victim)
	{
		BeamEnd = Hit.Location;
        if ((SparkTimer -= Dt) <= 0)
        {
            SparkTimer += .045f;
            if (auto* FX = GetWorld()->GetSubsystem<UBattleVFX>()) FX->BeamSparks(BeamEnd, Hit.ImpactNormal);
        }
		BeamDamageTime += Step;
		// Batch hit feedback so damage and spark counts are independent of frame rate.
		if (BeamDamageTime >= .1f || BeamTime >= BeamDuration)
		{
			const auto* VictimShip = Cast<AAIShip>(Victim);
            const bool Shield = VictimShip && VictimShip->CurrentShield > 0;
            const float Applied = UGameplayStatics::ApplyPointDamage(Victim, Damage * BeamDamageTime,
				GetActorForwardVector(), Hit, GetInstigatorController(), this, UDamageType::StaticClass());
			BeamDamageTime = 0.f;
			if (Applied > 0.f)
			{
				if (auto* FX = GetWorld()->GetSubsystem<UBattleVFX>())
				{
					const auto* HitPilot = Cast<AFighterPawn>(Victim);
					FX->Strike(BeamEnd, Hit.ImpactNormal, ActiveColor, .9f, Shield || (HitPilot && HitPilot->CurrentShield > 0),
					           VictimShip ? VictimShip->GetVelocityVector() : HitPilot ? HitPilot->GetVelocityVector() : FVector::ZeroVector);
				}
				if (AFighterPawn* Pawn = Cast<AFighterPawn>(Shooter))
				{
					const AAIShip* Ship = Cast<AAIShip>(Victim);
					Pawn->NotifyHitConfirmed(Ship && Ship->bDestroyed, Shield, Shield && Ship->CurrentShield <= 0);
				}
			}
		}
	}
	if (BeamTime >= BeamDuration) Destroy();
}

void AFighterProjectile::ConfigureRound(EFlightRound InRound, AActor* Target)
{
	Round = InRound;
	if (Round == EFlightRound::Plasma)
	{
		if (!bPlayerOwned)
		{
			SetLifeSpan(2.2f);
		}
		return;
	}

	const bool bRocket = Round == EFlightRound::Rocket;
	const bool bSeeker = Round == EFlightRound::Seeker;
	SetLifeSpan(bSeeker ? 4.0f : (bRocket ? 3.5f : 3.2f));
	Collision->SetSphereRadius(bRocket ? 110.f : (bSeeker ? 125.f : 115.f));

	Style = bRocket ? EShotStyle::Rocket : bSeeker ? EShotStyle::Seeker : EShotStyle::Pulse;
	if (bSeeker || bRocket)
	{
		GuidanceTarget = Target;
	}
	SetActorTickEnabled(true);
}

void AFighterProjectile::Tick(float Dt)
{
	Super::Tick(Dt);
	if (Style == EShotStyle::TwinLaser)
	{
		UpdateTwinBeam(Dt);
		return;
	}
	if (bConsumed) return;

	const FVector CurLocation = GetActorLocation();

	if (bPlayerOwned)
	{
		const float MyRadius = GetCollisionRadius();
		if (UCombatRegistrySubsystem* Reg = UCombatRegistrySubsystem::Get(GetWorld()))
		{
			TArray<AFighterProjectile*> NearbyRounds;
			Reg->QueryHostileRoundsInSegment(PrevLocation, CurLocation, MyRadius + 160.f, NearbyRounds);
			for (AFighterProjectile* Other : NearbyRounds)
			{
				if (!CanIntercept(Other)) continue;
				const FVector OtherCur = Other->GetActorLocation();
				FVector ImpactLoc;
				if (FlightCombat::SegmentsCross(PrevLocation, CurLocation,
				                                  Other->PrevLocation, OtherCur,
				                                  MyRadius + Other->GetCollisionRadius(), ImpactLoc))
				{
					ResolveInterception(Other, ImpactLoc);
					return;
				}
			}
		}
	}

	// Play one pass at closest approach, independent of the frame rate.
	if (!bPlayerOwned && !bPassedPlayer && GetWorld()->AllowAudioPlayback())
	{
		if (const AFighterPawn* Player = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0)))
		{
			if (SourceFaction != Player->GetFaction() && !Player->bDestroyed && !Player->IsInCutscene())
			{
				const FVector Offset = Player->GetActorLocation() - CurLocation;
				if (Tracks(Player) && !bWarnedPlayer && Offset.SizeSquared() < FMath::Square(15000.f))
				{
					bWarnedPlayer = true;
					UBattleAudio::PlayLocal(GetWorld(), TEXT("Incoming"), 0.18f, 1.15f);
				}
				const FVector Travel = CurLocation - PrevLocation;
				if (FVector::DotProduct(Offset, Travel) < 0.f &&
				    FVector::DotProduct(Offset + Travel, Travel) >= 0.f)
				{
					const float Range = FMath::PointDistToSegment(Player->GetActorLocation(), PrevLocation, CurLocation);
					if (Range < 3800.f)
					{
						bPassedPlayer = true;
						UBattleAudio::Play(GetWorld(), TEXT("Flyby"), CurLocation - FVector::VectorPlaneProject(Offset, Travel.GetSafeNormal()).GetSafeNormal()*1200,
						                   0.22f * (1.f - Range / 4100.f), 0.26f);
					}
				}
			}
		}
	}

	const bool bRocket = Round == EFlightRound::Rocket;
	const bool bSeeker = Round == EFlightRound::Seeker;

	if (bSeeker || bRocket)
	{
		AActor* Target = GuidanceTarget.Get();
		if (Target && !IsGuidanceTargetAlive(Target))
		{
			GuidanceTarget.Reset();
			Target = nullptr;
		}

		const float BlendAlpha = 1.f - FMath::Pow(0.8f, Dt * 25.f);
		FVector Vel = Movement->Velocity;

		if (bSeeker)
		{
			if (Target)
			{
				const FVector ToTarget = Target->GetActorLocation() - CurLocation;
				const FVector DesiredDir = ToTarget.GetSafeNormal();
				if (!DesiredDir.IsNearlyZero())
				{
					Vel = FMath::Lerp(Vel, DesiredDir * NominalSpeed, BlendAlpha);
					Movement->Velocity = Vel;
				}
			}
		}
		else if (bRocket)
		{
			float Pitch = Vel.Rotation().Pitch;
			if (Target)
			{
				const FVector ToTarget = Target->GetActorLocation() - CurLocation;
				if (!ToTarget.IsNearlyZero())
				{
					const float DesiredYaw = ToTarget.Rotation().Yaw;
					const float Turn = bPlayerOwned ? 95.f : 225.f;
                    Pitch = FMath::FInterpConstantTo(Pitch, float(ToTarget.Rotation().Pitch), Dt, Turn);
					const float DeltaYaw = FMath::FindDeltaAngleDegrees(RocketYawDeg, DesiredYaw);
					RocketYawDeg += FMath::Clamp(DeltaYaw, -Turn * Dt, Turn * Dt);
				}
			}
			const FVector ThrustDir = FRotator(Pitch, RocketYawDeg, 0.f).Vector();
			Vel = FMath::Lerp(Vel, ThrustDir * NominalSpeed, BlendAlpha);
			Movement->Velocity = Vel;
		}
	}

	PrevLocation = CurLocation;
}

void AFighterProjectile::HandleHit(UPrimitiveComponent* /*HitComp*/, AActor* OtherActor,
                                   UPrimitiveComponent* /*OtherComp*/, FVector /*NormalImpulse*/,
                                   const FHitResult& Hit)
{
	if (bConsumed || !OtherActor || OtherActor == this || OtherActor == GetOwner() || OtherActor == GetInstigator())
	{
		return;
	}

	if (AFighterProjectile* OtherRound = Cast<AFighterProjectile>(OtherActor))
	{
		if (CanIntercept(OtherRound))
		{
			const FVector ImpactLoc = Hit.ImpactPoint.IsZero()
				? (GetActorLocation() + OtherRound->GetActorLocation()) * 0.5f
				: FVector(Hit.ImpactPoint);
			ResolveInterception(OtherRound, ImpactLoc);
		}
		return;
	}

	if (const AAIShip* OtherShip = Cast<AAIShip>(OtherActor))
	{
		if (OtherShip->Faction == SourceFaction)
		{
			return;
		}
	}
	else if (const AFighterPawn* PlayerPawn = Cast<AFighterPawn>(OtherActor))
	{
		if (PlayerPawn->GetFaction() == SourceFaction)
		{
			return;
		}
	}

	bConsumed = true;
	if (Collision) Collision->SetCollisionEnabled(ECollisionEnabled::NoCollision);

	const FVector ImpactLoc = Hit.ImpactPoint.IsZero() ? GetActorLocation() : FVector(Hit.ImpactPoint);
	const auto* Ship = Cast<AAIShip>(OtherActor);
    const bool Shield = Ship && Ship->CurrentShield > 0;
    const auto* HitPilot = Cast<AFighterPawn>(OtherActor);
    const bool bPilotShield = HitPilot && HitPilot->CurrentShield > 0;
    const bool Lance = bPlayerOwned && Style == EShotStyle::Beam;
    FHitResult Contact = Hit;
    Contact.ImpactPoint = ImpactLoc;
    const float Applied = UGameplayStatics::ApplyPointDamage(
        OtherActor, Lance && !Shield ? Damage*1.15f : Damage, GetActorForwardVector(), Contact, GetInstigatorController(), this, UDamageType::StaticClass());
	if (Applied > 0.f)
	{
		if (AFighterPawn* OwnerPawn = Cast<AFighterPawn>(GetOwner()))
		{
			const bool bKill = Cast<AAIShip>(OtherActor) && Cast<AAIShip>(OtherActor)->bDestroyed;
			OwnerPawn->NotifyHitConfirmed(bKill, Shield, Shield && Ship->CurrentShield <= 0);
            // A blocking hit stops projectile movement. Continue with a fresh, single-use round.
            if (Lance && !bPierced && Ship && Ship->GetShipLengthCm() <= 2000)
            {
                FActorSpawnParameters Params;
                Params.Owner = OwnerPawn;
                Params.Instigator = OwnerPawn;
                Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
                const FVector Dir = GetActorForwardVector();
                if (auto* Next = GetWorld()->SpawnActor<AFighterProjectile>(GetActorLocation()+Dir*20.f,Dir.Rotation(),Params))
                {
                    Next->bPierced = true;
                    Next->Collision->IgnoreActorWhenMoving(OtherActor,true);
                    Next->InitProjectile(OwnerPawn,Dir*NominalSpeed,ActiveColor,SourceFaction,Damage*.65f,1.f,Style);
                    Next->SetLifeSpan(FMath::Max(.01f,GetLifeSpan()));
                    ASpaceEffectActor::SpawnHitSpark(GetWorld(), ImpactLoc, FLinearColor(.45f,.85f,1), 2.f);
                }
            }
		}
	}

	if (Round == EFlightRound::Rocket)
	{
		if (bPlayerOwned)
        {
            TArray<AAIShip*> Nearby;
            if (auto* Reg = UCombatRegistrySubsystem::Get(GetWorld())) Reg->QueryShipsNear(ImpactLoc,1150.f,Nearby);
            for (auto* Other : Nearby)
            {
                if (!IsValid(Other) || Other == Ship || Other->Faction == SourceFaction || Other->bDestroyed || Other->bArriving) continue;
                const float Falloff = 1.f - FVector::Dist(ImpactLoc, Other->GetActorLocation())/1150.f;
                if (Falloff > 0) UGameplayStatics::ApplyDamage(Other, Damage*.5f*Falloff, GetInstigatorController(),this, UDamageType::StaticClass());
            }
        }
        ASpaceEffectActor::SpawnExplosion(GetWorld(), ImpactLoc, 0.92f);
	}
	else
	{
		if (auto* FX = GetWorld()->GetSubsystem<UBattleVFX>())
		{
			const FVector Outward = Hit.ImpactNormal.IsNearlyZero()
				? (ImpactLoc - OtherActor->GetActorLocation()).GetSafeNormal() : FVector(Hit.ImpactNormal);
			const auto* Pilot = Cast<AFighterPawn>(OtherActor);
			const FVector Drift = Ship ? Ship->GetVelocityVector() : Pilot ? Pilot->GetVelocityVector() : FVector::ZeroVector;
			const float Size = Style == EShotStyle::Salvo ? 2.f : FMath::Clamp(FMath::Sqrt(Damage/26.f)*1.1f, .75f, 1.9f);
			FX->Strike(ImpactLoc, Outward, ActiveColor, Size, Shield || bPilotShield, Drift);
		}
	}
	Destroy();
}

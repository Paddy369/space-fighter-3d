#include "FighterProjectile.h"
#include "FlightCombat.h"

#include "AIShip.h"
#include "BattleAudio.h"
#include "Components/PointLightComponent.h"
#include "Components/SphereComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "FighterPawn.h"
#include "GameFramework/DamageType.h"
#include "GameFramework/ProjectileMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "SpaceEffectActor.h"
#include "UObject/ConstructorHelpers.h"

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

	BoltMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("BoltMesh"));
	BoltMesh->SetupAttachment(Collision);
	BoltMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	BoltMesh->SetCastShadow(false);
	BoltMesh->SetRelativeRotation(FRotator(90.f, 0.f, 0.f));
	BoltMesh->SetRelativeScale3D(FVector(0.32f, 0.32f, 7.2f));

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CylinderAsset(
		TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	if (CylinderAsset.Succeeded())
	{
		BoltMesh->SetStaticMesh(CylinderAsset.Object);
	}

	static ConstructorHelpers::FObjectFinder<UStaticMesh> SphereAsset(
		TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	if (SphereAsset.Succeeded())
	{
		SphereMesh = SphereAsset.Object;
	}

	BoltLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("BoltLight"));
	BoltLight->SetupAttachment(Collision);
	BoltLight->SetIntensity(12000.f);
	BoltLight->SetAttenuationRadius(1800.f);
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
	if (SourceFaction == Other->SourceFaction) return false;
	// RS2 C1/C2 rule: only player rounds (ZC) intercept hostile rounds (yZ).
	// Allied AI fire (IC) passes through enemy fire without intercepting.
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

	ASpaceEffectActor::SpawnHitSpark(GetWorld(), ImpactLoc, FLinearColor(1.0f, 0.94f, 0.58f), 1.45f);
	UBattleAudio::Play(GetWorld(), TEXT("Pulse"), ImpactLoc, 0.16f);

	Other->Destroy();
	Destroy();
}

void AFighterProjectile::InitProjectile(AActor* InOwner,
                                        const FVector& InitialVelocity,
                                        const FLinearColor& BoltColor,
                                        EShipFaction InFaction,
                                        float InDamage,
                                        float BoltScale)
{
	SetOwner(InOwner);
	ActiveColor = BoltColor;
	SourceFaction = InFaction;
	Damage = InDamage;
	bPlayerOwned = (Cast<AFighterPawn>(InOwner) != nullptr);
	bConsumed = false;

	const EShipFaction Enemy = InFaction == EShipFaction::Katuri ? EShipFaction::Terran : EShipFaction::Katuri;
	Collision->SetCollisionResponseToAllChannels(ECR_Ignore);
	if (bPlayerOwned)
	{
		// Player rounds (ZC): hit hostile hulls and shoot down hostile rounds; ignore allies & own fire.
		Collision->SetCollisionObjectType(FlightCombat::PlayerRoundChannel());
		Collision->SetCollisionResponseToChannel(FlightCombat::HullChannel(Enemy), ECR_Block);
		Collision->SetCollisionResponseToChannel(FlightCombat::HostileRoundChannel(), ECR_Block);
	}
	else if (InFaction == EShipFaction::Terran)
	{
		// Hostile rounds (yZ): hit allied hulls/player and can be shot down by player rounds; ignore allied AI rounds.
		Collision->SetCollisionObjectType(FlightCombat::HostileRoundChannel());
		Collision->SetCollisionResponseToChannel(FlightCombat::HullChannel(Enemy), ECR_Block);
		Collision->SetCollisionResponseToChannel(FlightCombat::PlayerRoundChannel(), ECR_Block);
	}
	else
	{
		// Allied AI rounds (IC): hit hostile hulls only; pass through all rounds, allies, and player.
		Collision->SetCollisionObjectType(ECC_WorldDynamic);
		Collision->SetCollisionResponseToChannel(FlightCombat::HullChannel(Enemy), ECR_Block);
	}

	Collision->SetSphereRadius(95.f * FMath::Clamp(BoltScale, 0.7f, 2.2f));
	if (BoltMesh)
	{
		BoltMesh->SetRelativeScale3D(FVector(0.32f * BoltScale, 0.32f * BoltScale, 7.2f * BoltScale));
		if (UMaterialInterface* BoltMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materials/M_PlasmaBolt.M_PlasmaBolt")))
		{
			UMaterialInstanceDynamic* MID = UMaterialInstanceDynamic::Create(BoltMat, BoltMesh);
			MID->SetVectorParameterValue(TEXT("BoltColor"), BoltColor);
			BoltMesh->SetMaterial(0, MID);
		}
	}

	if (BoltLight)
	{
		BoltLight->SetLightColor(BoltColor);
		BoltLight->SetIntensity(12000.f * BoltScale);
	}

	FVector FlatVel = InitialVelocity;
	FlatVel.Z = 0.f;
	NominalSpeed = FMath::Max(100.f, FlatVel.Size2D());
	RocketYawDeg = FlatVel.Rotation().Yaw;
	PrevLocation = GetActorLocation();
	PrevLocation.Z = 0.f;

	if (Movement)
	{
		Movement->Velocity = FlatVel;
	}
	SetActorRotation(FlatVel.Rotation());

	// Enable ticking on player & hostile rounds for swept cross-frame interception tracking.
	if (bPlayerOwned || InFaction == EShipFaction::Terran)
	{
		SetActorTickEnabled(true);
	}
}

void AFighterProjectile::ConfigureRound(EFlightRound InRound, AActor* Target)
{
	Round = InRound;
	if (Round == EFlightRound::Plasma)
	{
		// Grade 3 AI turret bolts live 2.2s (RS2 fast turret pulse), player plasma keeps 3.2s.
		if (!bPlayerOwned)
		{
			SetLifeSpan(2.2f);
		}
		return;
	}

	const bool bRocket = Round == EFlightRound::Rocket;
	const bool bSeeker = Round == EFlightRound::Seeker;
	// RS2 lifetimes: Grade 1 Pulse = 80 ticks (3.2s), Grade 2 Seeker = 100 ticks (4.0s), Grade 4 Rocket = ~3.5s.
	SetLifeSpan(bSeeker ? 4.0f : (bRocket ? 3.5f : 3.2f));
	Collision->SetSphereRadius(bRocket ? 105.f : (bSeeker ? 120.f : 110.f));

	UStaticMesh* Sphere = SphereMesh
		? SphereMesh.Get()
		: LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	if (!bRocket && Sphere)
	{
		BoltMesh->SetStaticMesh(Sphere);
		BoltMesh->SetRelativeScale3D(FVector(bSeeker ? 3.6f : 2.9f));
	}
	if (Round == EFlightRound::Pulse) return;

	// Exhaust samples stay behind in world space as seekers and guided rockets curve.
	UMaterialInterface* Glow = BoltMesh->GetMaterial(0);
	if (bRocket)
	{
		BoltMesh->SetRelativeScale3D(FVector(1.7f, 1.7f, 6.8f));
		if (BoltMesh->GetStaticMesh())
		{
			BoltMesh->SetMaterial(0, BoltMesh->GetStaticMesh()->GetMaterial(0));
		}
		if (Sphere)
		{
			UStaticMeshComponent* Nose = NewObject<UStaticMeshComponent>(this);
			Nose->SetStaticMesh(Sphere);
			Nose->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Nose->SetCastShadow(false);
			Nose->SetupAttachment(Collision);
			Nose->SetRelativeLocation(FVector(330.f, 0.f, 0.f));
			Nose->SetRelativeScale3D(FVector(2.5f, 1.9f, 1.9f));
			Nose->SetMaterial(0, Glow);
			Nose->RegisterComponent();
		}
	}
	if (Sphere)
	{
		for (int32 I = 0; I < 8; ++I)
		{
			UStaticMeshComponent* Ember = NewObject<UStaticMeshComponent>(this);
			Ember->SetStaticMesh(Sphere);
			Ember->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Ember->SetCastShadow(false);
			Ember->SetupAttachment(Collision);
			Ember->SetAbsolute(true, false, false);
			Ember->SetWorldLocation(GetActorLocation());
			Ember->SetRelativeScale3D(FVector(2.5f - I * 0.28f));
			Ember->SetMaterial(0, Glow);
			Ember->RegisterComponent();
			Trail.Add(Ember);
		}
	}
	if (bSeeker || bRocket)
	{
		GuidanceTarget = Target;
	}
	SetActorTickEnabled(true);
}

void AFighterProjectile::Tick(float Dt)
{
	Super::Tick(Dt);
	if (bConsumed) return;

	const FVector CurLocation(GetActorLocation().X, GetActorLocation().Y, 0.f);

	// Swept relative-motion interception check catches oblique fast crossings at 30/60/120 FPS.
	if (bPlayerOwned)
	{
		const float MyRadius = GetCollisionRadius();
		for (TActorIterator<AFighterProjectile> It(GetWorld()); It; ++It)
		{
			AFighterProjectile* Other = *It;
			if (!CanIntercept(Other)) continue;
			const FVector OtherCur(Other->GetActorLocation().X, Other->GetActorLocation().Y, 0.f);
			FVector ImpactLoc;
			if (FlightCombat::SegmentsCross2D(PrevLocation, CurLocation,
			                                  Other->PrevLocation, OtherCur,
			                                  MyRadius + Other->GetCollisionRadius(), ImpactLoc))
			{
				ResolveInterception(Other, ImpactLoc);
				return;
			}
		}
	}

	Age += Dt;
	const bool bRocket = Round == EFlightRound::Rocket;
	const bool bSeeker = Round == EFlightRound::Seeker;

	if (bSeeker || bRocket)
	{
		AActor* Target = GuidanceTarget.Get();
		if (Target && !IsGuidanceTargetAlive(Target))
		{
			// Dead/escaped target clears pursuit permanently; never acquires a replacement.
			GuidanceTarget.Reset();
			Target = nullptr;
		}

		// Frame-rate independent RS2 25 Hz momentum retention: V' = 0.8 * V + 0.2 * TargetVel.
		const float BlendAlpha = 1.f - FMath::Pow(0.8f, Dt * 25.f);
		FVector Vel(Movement->Velocity.X, Movement->Velocity.Y, 0.f);

		if (bSeeker)
		{
			if (Target)
			{
				const FVector ToTarget(Target->GetActorLocation().X - CurLocation.X,
				                       Target->GetActorLocation().Y - CurLocation.Y, 0.f);
				const FVector DesiredDir = ToTarget.GetSafeNormal2D();
				if (!DesiredDir.IsNearlyZero())
				{
					// Boomerang pursuit: slows on reversal and curls back while target remains alive.
					Vel = FMath::Lerp(Vel, DesiredDir * NominalSpeed, BlendAlpha);
					Vel.Z = 0.f;
					Movement->Velocity = Vel;
				}
			}
		}
		else if (bRocket)
		{
			if (Target)
			{
				// RS2 Grade 4 rocket: turns heading by at most 0.8 of a 32-direction frame per 25 Hz tick (9 deg/tick = 225 deg/s).
				const FVector ToTarget(Target->GetActorLocation().X - CurLocation.X,
				                       Target->GetActorLocation().Y - CurLocation.Y, 0.f);
				if (!ToTarget.IsNearlyZero())
				{
					const float DesiredYaw = ToTarget.Rotation().Yaw;
					const float DeltaYaw = FMath::FindDeltaAngleDegrees(RocketYawDeg, DesiredYaw);
					RocketYawDeg += FMath::Clamp(DeltaYaw, -225.f * Dt, 225.f * Dt);
				}
			}
			const FVector ThrustDir = FRotator(0.f, RocketYawDeg, 0.f).Vector();
			Vel = FMath::Lerp(Vel, ThrustDir * NominalSpeed, BlendAlpha);
			Vel.Z = 0.f;
			Movement->Velocity = Vel;
		}
	}

	if (Trail.Num() > 0)
	{
		const FVector Heading = Movement->Velocity.GetSafeNormal2D();
		FVector Previous = CurLocation - Heading * (bRocket ? 380.f : 100.f);
		for (UStaticMeshComponent* Ember : Trail)
		{
			if (!Ember) continue;
			const FVector Here = FMath::Lerp(Ember->GetComponentLocation(), Previous, 1.f - FMath::Exp(-Dt * 42.f));
			Ember->SetWorldLocation(Here);
			Previous = Here;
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
	const float Applied = UGameplayStatics::ApplyDamage(
		OtherActor, Damage, GetInstigatorController(), this, UDamageType::StaticClass());
	if (Applied > 0.f)
	{
		if (AFighterPawn* OwnerPawn = Cast<AFighterPawn>(GetOwner()))
		{
			const bool bKill = Cast<AAIShip>(OtherActor) && Cast<AAIShip>(OtherActor)->bDestroyed;
			OwnerPawn->NotifyHitConfirmed(bKill);
		}
	}

	if (Round == EFlightRound::Rocket)
	{
		ASpaceEffectActor::SpawnExplosion(GetWorld(), ImpactLoc, 0.82f);
	}
	else
	{
		ASpaceEffectActor::SpawnHitSpark(GetWorld(), ImpactLoc, ActiveColor, 1.1f);
	}
	Destroy();
}

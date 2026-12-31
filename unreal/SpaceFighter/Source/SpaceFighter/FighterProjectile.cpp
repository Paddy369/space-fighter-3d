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

	// Inner incandescent core
	BoltMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("BoltMesh"));
	BoltMesh->SetupAttachment(Collision);
	BoltMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	BoltMesh->SetCastShadow(false);
	BoltMesh->SetRelativeRotation(FRotator(90.f, 0.f, 0.f));
	BoltMesh->SetRelativeScale3D(FVector(0.36f, 0.36f, 9.5f));

	// Outer saturated neon plasma sheath
	AuraMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("AuraMesh"));
	AuraMesh->SetupAttachment(Collision);
	AuraMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	AuraMesh->SetCastShadow(false);
	AuraMesh->SetRelativeRotation(FRotator(90.f, 0.f, 0.f));
	AuraMesh->SetRelativeScale3D(FVector(0.92f, 0.92f, 12.2f));

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CylinderAsset(
		TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	if (CylinderAsset.Succeeded())
	{
		BoltMesh->SetStaticMesh(CylinderAsset.Object);
		AuraMesh->SetStaticMesh(CylinderAsset.Object);
	}

	static ConstructorHelpers::FObjectFinder<UStaticMesh> SphereAsset(
		TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	if (SphereAsset.Succeeded())
	{
		SphereMesh = SphereAsset.Object;
	}

	static ConstructorHelpers::FObjectFinder<UStaticMesh> ConeAsset(
		TEXT("/Engine/BasicShapes/Cone.Cone"));
	if (ConeAsset.Succeeded())
	{
		ConeMesh = ConeAsset.Object;
	}

	BoltLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("BoltLight"));
	BoltLight->SetupAttachment(Collision);
	BoltLight->SetIntensity(24000.f);
	BoltLight->SetAttenuationRadius(2600.f);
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
	ActiveScale = BoltScale;
	SourceFaction = InFaction;
	Damage = InDamage;
	bPlayerOwned = (Cast<AFighterPawn>(InOwner) != nullptr);
	bConsumed = false;

	const EShipFaction Enemy = InFaction == EShipFaction::Katuri ? EShipFaction::Terran : EShipFaction::Katuri;
	Collision->SetCollisionResponseToAllChannels(ECR_Ignore);
	if (bPlayerOwned)
	{
		Collision->SetCollisionObjectType(FlightCombat::PlayerRoundChannel());
		Collision->SetCollisionResponseToChannel(FlightCombat::HullChannel(Enemy), ECR_Block);
		Collision->SetCollisionResponseToChannel(FlightCombat::HostileRoundChannel(), ECR_Block);
	}
	else if (InFaction == EShipFaction::Terran)
	{
		Collision->SetCollisionObjectType(FlightCombat::HostileRoundChannel());
		Collision->SetCollisionResponseToChannel(FlightCombat::HullChannel(Enemy), ECR_Block);
		Collision->SetCollisionResponseToChannel(FlightCombat::PlayerRoundChannel(), ECR_Block);
	}
	else
	{
		Collision->SetCollisionObjectType(ECC_WorldDynamic);
		Collision->SetCollisionResponseToChannel(FlightCombat::HullChannel(Enemy), ECR_Block);
	}

	Collision->SetSphereRadius(95.f * FMath::Clamp(BoltScale, 0.7f, 2.2f));
	if (UMaterialInterface* BoltMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materials/M_PlasmaBolt.M_PlasmaBolt")))
	{
		if (BoltMesh)
		{
			BoltMesh->SetRelativeScale3D(FVector(0.38f * BoltScale, 0.38f * BoltScale, 10.5f * BoltScale));
			UMaterialInstanceDynamic* CoreMID = UMaterialInstanceDynamic::Create(BoltMat, BoltMesh);
			CoreMID->SetVectorParameterValue(TEXT("BoltColor"), FLinearColor::LerpUsingHSV(BoltColor, FLinearColor::White, 0.16f));
			CoreMID->SetScalarParameterValue(TEXT("Intensity"), 4.2f);
			BoltMesh->SetMaterial(0, CoreMID);
		}
		if (AuraMesh)
		{
			AuraMesh->SetVisibility(true);
			AuraMesh->SetRelativeScale3D(FVector(1.18f * BoltScale, 1.18f * BoltScale, 14.5f * BoltScale));
			UMaterialInstanceDynamic* AuraMID = UMaterialInstanceDynamic::Create(BoltMat, AuraMesh);
			AuraMID->SetVectorParameterValue(TEXT("BoltColor"), BoltColor);
			AuraMID->SetScalarParameterValue(TEXT("Intensity"), 2.4f);
			AuraMesh->SetMaterial(0, AuraMID);
		}
	}

	if (BoltLight)
	{
		BoltLight->SetLightColor(BoltColor);
		BoltLight->SetIntensity(26000.f * BoltScale);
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

	// Crisp glowing slipstream wake behind every fast plasma/beam/bolt shot
	if (UStaticMesh* Sph = SphereMesh ? SphereMesh.Get() : LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere")))
	{
		if (UMaterialInterface* Glow = AuraMesh ? AuraMesh->GetMaterial(0) : BoltMesh->GetMaterial(0))
		{
			for (int32 I = 0; I < 3; ++I)
			{
				UStaticMeshComponent* Streak = NewObject<UStaticMeshComponent>(this);
				Streak->SetStaticMesh(Sph);
				Streak->SetCollisionEnabled(ECollisionEnabled::NoCollision);
				Streak->SetCastShadow(false);
				Streak->SetupAttachment(Collision);
				Streak->SetRelativeLocation(FVector(-(460.f + I * 360.f) * BoltScale, 0.f, 0.f));
				Streak->SetRelativeScale3D(FVector(4.8f - I * 1.1f, 0.72f - I * 0.16f, 0.72f - I * 0.16f) * BoltScale);
				Streak->SetMaterial(0, Glow);
				Streak->RegisterComponent();
				Trail.Add(Streak);
			}
		}
	}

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
		if (!bPlayerOwned)
		{
			SetLifeSpan(2.2f);
		}
		return;
	}

	// Remove default slipstream wake when replacing with pulse/seeker/rocket geometry
	for (UStaticMeshComponent* Old : Trail)
	{
		if (Old) Old->DestroyComponent();
	}
	Trail.Empty();

	const bool bRocket = Round == EFlightRound::Rocket;
	const bool bSeeker = Round == EFlightRound::Seeker;
	SetLifeSpan(bSeeker ? 4.0f : (bRocket ? 3.5f : 3.2f));
	Collision->SetSphereRadius(bRocket ? 110.f : (bSeeker ? 125.f : 115.f));

	UStaticMesh* Sphere = SphereMesh
		? SphereMesh.Get()
		: LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	UStaticMesh* Cone = ConeMesh
		? ConeMesh.Get()
		: LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cone.Cone"));

	UMaterialInterface* OrbMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materials/M_EnergyOrb.M_EnergyOrb"));
	UMaterialInterface* BoltMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materials/M_PlasmaBolt.M_PlasmaBolt"));
	UMaterialInterface* PlumeMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materials/M_EnginePlume.M_EnginePlume"));

	if (Round == EFlightRound::Pulse)
	{
		if (Sphere)
		{
			BoltMesh->SetStaticMesh(Sphere);
			BoltMesh->SetRelativeScale3D(FVector(3.2f * ActiveScale));
			if (OrbMat)
			{
				UMaterialInstanceDynamic* CoreMID = UMaterialInstanceDynamic::Create(OrbMat, BoltMesh);
				CoreMID->SetVectorParameterValue(TEXT("OrbColor"), FLinearColor::LerpUsingHSV(ActiveColor, FLinearColor::White, 0.35f));
				CoreMID->SetScalarParameterValue(TEXT("Intensity"), 11.0f);
				BoltMesh->SetMaterial(0, CoreMID);
			}
			AuraMesh->SetStaticMesh(Sphere);
			AuraMesh->SetVisibility(true);
			AuraMesh->SetRelativeScale3D(FVector(5.4f * ActiveScale));
			if (BoltMat)
			{
				UMaterialInstanceDynamic* AuraMID = UMaterialInstanceDynamic::Create(BoltMat, AuraMesh);
				AuraMID->SetVectorParameterValue(TEXT("BoltColor"), ActiveColor);
				AuraMID->SetScalarParameterValue(TEXT("Intensity"), 5.5f);
				AuraMesh->SetMaterial(0, AuraMID);
			}
		}
		return;
	}

	if (bSeeker && Sphere)
	{
		BoltMesh->SetStaticMesh(Sphere);
		BoltMesh->SetRelativeScale3D(FVector(4.4f));
		if (OrbMat)
		{
			UMaterialInstanceDynamic* OrbMID = UMaterialInstanceDynamic::Create(OrbMat, BoltMesh);
			OrbMID->SetVectorParameterValue(TEXT("OrbColor"), ActiveColor);
			OrbMID->SetScalarParameterValue(TEXT("Intensity"), 12.0f);
			BoltMesh->SetMaterial(0, OrbMID);
		}
		// Outer swirling plasma halo ring
		SeekerRing = NewObject<UStaticMeshComponent>(this);
		SeekerRing->SetStaticMesh(Sphere);
		SeekerRing->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		SeekerRing->SetCastShadow(false);
		SeekerRing->SetupAttachment(Collision);
		SeekerRing->SetRelativeScale3D(FVector(7.8f, 7.8f, 0.7f));
		if (BoltMat)
		{
			UMaterialInstanceDynamic* RingMID = UMaterialInstanceDynamic::Create(BoltMat, SeekerRing);
			RingMID->SetVectorParameterValue(TEXT("BoltColor"), FLinearColor::LerpUsingHSV(ActiveColor, FLinearColor::White, 0.25f));
			RingMID->SetScalarParameterValue(TEXT("Intensity"), 7.0f);
			SeekerRing->SetMaterial(0, RingMID);
		}
		SeekerRing->RegisterComponent();
		AuraMesh->SetVisibility(false);
	}
	else if (bRocket)
	{
		AuraMesh->SetVisibility(false);
		BoltMesh->SetRelativeScale3D(FVector(1.8f, 1.8f, 7.5f));
		if (BoltMesh->GetStaticMesh())
		{
			BoltMesh->SetMaterial(0, BoltMesh->GetStaticMesh()->GetMaterial(0));
		}
		// Glowing warhead nose cone
		if (Sphere && BoltMat)
		{
			UStaticMeshComponent* Nose = NewObject<UStaticMeshComponent>(this);
			Nose->SetStaticMesh(Sphere);
			Nose->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Nose->SetCastShadow(false);
			Nose->SetupAttachment(Collision);
			Nose->SetRelativeLocation(FVector(360.f, 0.f, 0.f));
			Nose->SetRelativeScale3D(FVector(2.8f, 2.0f, 2.0f));
			UMaterialInstanceDynamic* NoseMID = UMaterialInstanceDynamic::Create(BoltMat, Nose);
			NoseMID->SetVectorParameterValue(TEXT("BoltColor"), ActiveColor);
			NoseMID->SetScalarParameterValue(TEXT("Intensity"), 11.0f);
			Nose->SetMaterial(0, NoseMID);
			Nose->RegisterComponent();
		}
		// Blazing orange-white afterburner cone on the rocket tail
		if (Cone && PlumeMat)
		{
			UStaticMeshComponent* Flame = NewObject<UStaticMeshComponent>(this);
			Flame->SetStaticMesh(Cone);
			Flame->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Flame->SetCastShadow(false);
			Flame->SetupAttachment(Collision);
			Flame->SetRelativeRotation(FRotator(-90.f, 0.f, 0.f));
			Flame->SetRelativeLocation(FVector(-620.f, 0.f, 0.f));
			Flame->SetRelativeScale3D(FVector(2.4f, 2.4f, 6.2f));
			UMaterialInstanceDynamic* FlameMID = UMaterialInstanceDynamic::Create(PlumeMat, Flame);
			FlameMID->SetVectorParameterValue(TEXT("FlameColor"), FLinearColor(1.0f, 0.56f, 0.14f));
			Flame->SetMaterial(0, FlameMID);
			Flame->RegisterComponent();
		}
	}

	// Rich color-gradient comet / rocket exhaust wake staying behind in world space
	if (Sphere && BoltMat)
	{
		const int32 Segs = bRocket ? 12 : 10;
		for (int32 I = 0; I < Segs; ++I)
		{
			const float Frac = float(I) / float(Segs - 1);
			UStaticMeshComponent* Ember = NewObject<UStaticMeshComponent>(this);
			Ember->SetStaticMesh(Sphere);
			Ember->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Ember->SetCastShadow(false);
			Ember->SetupAttachment(Collision);
			Ember->SetAbsolute(true, false, false);
			Ember->SetWorldLocation(GetActorLocation());
			Ember->SetRelativeScale3D(FVector(FMath::Lerp(bRocket ? 3.2f : 3.0f, 0.55f, Frac)));
			UMaterialInstanceDynamic* TrailMID = UMaterialInstanceDynamic::Create(BoltMat, Ember);
			const FLinearColor TCol = bRocket
				? FLinearColor::LerpUsingHSV(FLinearColor(1.0f, 0.85f, 0.25f), FLinearColor(0.95f, 0.22f, 0.04f), Frac)
				: FLinearColor::LerpUsingHSV(ActiveColor, FLinearColor(0.6f, 0.2f, 1.0f), Frac * 0.45f);
			TrailMID->SetVectorParameterValue(TEXT("BoltColor"), TCol);
			TrailMID->SetScalarParameterValue(TEXT("Intensity"), FMath::Lerp(8.5f, 2.2f, Frac));
			Ember->SetMaterial(0, TrailMID);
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

	// Play one pass at closest approach, independent of the frame rate.
	if (!bPlayerOwned && !bPassedPlayer && GetWorld()->AllowAudioPlayback())
	{
		if (const AFighterPawn* Player = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0)))
		{
			if (SourceFaction != Player->GetFaction() && !Player->bDestroyed && !Player->IsInCutscene())
			{
				const FVector Offset = Player->GetActorLocation() - CurLocation;
				if (Tracks(Player) && !bWarnedPlayer && Offset.SizeSquared2D() < FMath::Square(15000.f))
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
						UBattleAudio::Play(GetWorld(), TEXT("Flyby"), CurLocation,
						                   0.22f * (1.f - Range / 4100.f), 0.26f);
					}
				}
			}
		}
	}

	Age += Dt;
	if (SeekerRing)
	{
		SeekerRing->AddLocalRotation(FRotator(180.f * Dt, 320.f * Dt, 90.f * Dt));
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

		if (Trail.Num() > 0)
		{
			const FVector Heading = Movement->Velocity.GetSafeNormal2D();
			FVector Previous = CurLocation - Heading * (bRocket ? 420.f : 110.f);
			for (UStaticMeshComponent* Ember : Trail)
			{
				if (!Ember) continue;
				const FVector Here = FMath::Lerp(Ember->GetComponentLocation(), Previous, 1.f - FMath::Exp(-Dt * 42.f));
				Ember->SetWorldLocation(Here);
				Previous = Here;
			}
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
		ASpaceEffectActor::SpawnExplosion(GetWorld(), ImpactLoc, 0.92f);
	}
	else
	{
		ASpaceEffectActor::SpawnHitSpark(GetWorld(), ImpactLoc, ActiveColor, 1.35f);
	}
	Destroy();
}

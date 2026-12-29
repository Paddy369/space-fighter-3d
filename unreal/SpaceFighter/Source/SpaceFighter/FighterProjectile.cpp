#include "FighterProjectile.h"
#include "FlightCombat.h"

#include "AIShip.h"
#include "Components/PointLightComponent.h"
#include "Components/SphereComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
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

	const EShipFaction Enemy = InFaction == EShipFaction::Katuri ? EShipFaction::Terran : EShipFaction::Katuri;
	Collision->SetCollisionResponseToChannel(FlightCombat::HullChannel(Enemy), ECR_Block);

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
	if (Movement)
	{
		Movement->Velocity = FlatVel;
	}
	SetActorRotation(FlatVel.Rotation());
}

void AFighterProjectile::ConfigureRound(EFlightRound InRound, AActor* Target)
{
    Round = InRound;
    if (Round == EFlightRound::Plasma) return;
    const bool bRocket = Round == EFlightRound::Rocket;
    const bool bGuided = Round == EFlightRound::Seeker;
    SetLifeSpan(bGuided ? 5.2f : 4.5f);
    Collision->SetSphereRadius(bRocket ? 102.f : 135.f);

    UStaticMesh* Sphere = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere"));
    if (!bRocket)
    {
        BoltMesh->SetStaticMesh(Sphere);
        BoltMesh->SetRelativeScale3D(FVector(bGuided ? 3.8f : 3.1f));
    }
    if (Round == EFlightRound::Pulse) return;

    // Exhaust samples stay behind in world space as the seeker bends.
    UMaterialInterface* Glow = BoltMesh->GetMaterial(0);
    if (bRocket)
    {
        BoltMesh->SetRelativeScale3D(FVector(1.7, 1.7, 6.8));
        BoltMesh->SetMaterial(0, BoltMesh->GetStaticMesh()->GetMaterial(0));
        UStaticMeshComponent* Nose = NewObject<UStaticMeshComponent>(this);
        Nose->SetStaticMesh(Sphere);
        Nose->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Nose->SetCastShadow(false);
        Nose->SetupAttachment(Collision);
        Nose->SetRelativeLocation(FVector(330, 0, 0));
        Nose->SetRelativeScale3D(FVector(2.5, 1.9, 1.9));
        Nose->SetMaterial(0, Glow);
        Nose->RegisterComponent();
    }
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
    if (bGuided) GuidanceTarget = Target;
    SetActorTickEnabled(true);
}

void AFighterProjectile::Tick(float Dt)
{
    Super::Tick(Dt);
    Age += Dt;
    const bool bRocket = Round == EFlightRound::Rocket;
    const FVector Heading = Movement->Velocity.GetSafeNormal2D();
    if (bRocket)
    {
        // Straight boost after an initial slow launch gives a dodge window.
        Movement->Velocity = Heading * FMath::Lerp(4600.f, 17800.f, FMath::SmoothStep(0.12f, 0.95f, Age));
    }
    else if (AActor* Target = GuidanceTarget.Get(); Target && Age < 3.6f)
    {
        const FVector Desired = (Target->GetActorLocation() - GetActorLocation()).GetSafeNormal2D();
        const float Error = FMath::FindDeltaAngleDegrees(Heading.Rotation().Yaw, Desired.Rotation().Yaw);
        // Lose lock after a fly-by. A missed round continues ballistically.
        if (FMath::Abs(Error) > 95.f) GuidanceTarget.Reset();
        else Movement->Velocity = Movement->Velocity.RotateAngleAxis(
            FMath::Clamp(Error, -58.f * Dt, 58.f * Dt), FVector::UpVector);
    }
    FVector Previous = GetActorLocation() - Heading * (bRocket ? 380.f : 100.f);
    for (UStaticMeshComponent* Ember : Trail)
    {
        const FVector Here = FMath::Lerp(Ember->GetComponentLocation(), Previous, 1.f - FMath::Exp(-Dt * 42.f));
        Ember->SetWorldLocation(Here);
        Previous = Here;
    }
}

void AFighterProjectile::HandleHit(UPrimitiveComponent* /*HitComp*/, AActor* OtherActor,
                                   UPrimitiveComponent* /*OtherComp*/, FVector /*NormalImpulse*/,
                                   const FHitResult& Hit)
{
	if (!OtherActor || OtherActor == this || OtherActor == GetOwner() || OtherActor == GetInstigator())
	{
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

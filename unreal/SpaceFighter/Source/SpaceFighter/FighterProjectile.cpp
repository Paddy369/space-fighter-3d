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
	PrimaryActorTick.bCanEverTick = false;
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

	ASpaceEffectActor::SpawnHitSpark(GetWorld(), ImpactLoc, ActiveColor, 1.1f);
	Destroy();
}

#include "FighterProjectile.h"

#include "Components/PointLightComponent.h"
#include "Components/SphereComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/DamageType.h"
#include "GameFramework/ProjectileMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "UObject/ConstructorHelpers.h"

AFighterProjectile::AFighterProjectile()
{
	PrimaryActorTick.bCanEverTick = false;
	InitialLifeSpan = 3.5f;

	Collision = CreateDefaultSubobject<USphereComponent>(TEXT("Collision"));
	Collision->InitSphereRadius(45.f);
	Collision->SetCollisionProfileName(TEXT("BlockAllDynamic"));
	Collision->SetNotifyRigidBodyCollision(true);
	Collision->SetGenerateOverlapEvents(false);
	Collision->OnComponentHit.AddDynamic(this, &AFighterProjectile::HandleHit);
	RootComponent = Collision;

	BoltMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("BoltMesh"));
	BoltMesh->SetupAttachment(Collision);
	BoltMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	BoltMesh->SetCastShadow(false);
	BoltMesh->SetRelativeRotation(FRotator(90.f, 0.f, 0.f));
	BoltMesh->SetRelativeScale3D(FVector(0.22f, 0.22f, 3.6f));

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CylinderAsset(
		TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	if (CylinderAsset.Succeeded())
	{
		BoltMesh->SetStaticMesh(CylinderAsset.Object);
	}

	static ConstructorHelpers::FObjectFinder<UMaterialInterface> BasicMatAsset(
		TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
	if (BasicMatAsset.Succeeded())
	{
		BoltMesh->SetMaterial(0, BasicMatAsset.Object);
	}

	BoltLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("BoltLight"));
	BoltLight->SetupAttachment(Collision);
	BoltLight->SetIntensity(8000.f);
	BoltLight->SetAttenuationRadius(1200.f);
	BoltLight->SetCastShadows(false);
	BoltLight->SetLightColor(ActiveColor);

	Movement = CreateDefaultSubobject<UProjectileMovementComponent>(TEXT("Movement"));
	Movement->UpdatedComponent = Collision;
	Movement->InitialSpeed = 28000.f;
	Movement->MaxSpeed = 40000.f;
	Movement->ProjectileGravityScale = 0.f;
	Movement->bRotationFollowsVelocity = true;
	Movement->bShouldBounce = false;
}

void AFighterProjectile::InitProjectile(AActor* InOwner, const FVector& InitialVelocity, const FLinearColor& BoltColor)
{
	SetOwner(InOwner);
	ActiveColor = BoltColor;

	if (InOwner)
	{
		Collision->IgnoreActorWhenMoving(InOwner, true);
		if (UPrimitiveComponent* OwnerRoot = Cast<UPrimitiveComponent>(InOwner->GetRootComponent()))
		{
			OwnerRoot->IgnoreActorWhenMoving(this, true);
		}
	}

	if (BoltLight)
	{
		BoltLight->SetLightColor(BoltColor);
	}

	if (BoltMesh)
	{
		if (UMaterialInstanceDynamic* MID = BoltMesh->CreateAndSetMaterialInstanceDynamic(0))
		{
			MID->SetVectorParameterValue(TEXT("Color"), BoltColor * 4.f);
		}
	}

	if (Movement)
	{
		Movement->Velocity = InitialVelocity;
	}
	SetActorRotation(InitialVelocity.Rotation());
}

void AFighterProjectile::HandleHit(UPrimitiveComponent* /*HitComp*/, AActor* OtherActor,
                                   UPrimitiveComponent* /*OtherComp*/, FVector /*NormalImpulse*/,
                                   const FHitResult& Hit)
{
	if (!OtherActor || OtherActor == this || OtherActor == GetOwner() || OtherActor == GetInstigator())
	{
		return;
	}

	UGameplayStatics::ApplyDamage(OtherActor, Damage, GetInstigatorController(), this, UDamageType::StaticClass());
	SpawnImpactFlash(Hit.ImpactPoint.IsZero() ? GetActorLocation() : FVector(Hit.ImpactPoint), ActiveColor);
	Destroy();
}

void AFighterProjectile::SpawnImpactFlash(const FVector& Location, const FLinearColor& Color) const
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AActor* Flash = World->SpawnActor<AActor>(AActor::StaticClass(), Location, FRotator::ZeroRotator, Params);
	if (!Flash)
	{
		return;
	}

	UPointLightComponent* Light = NewObject<UPointLightComponent>(Flash);
	if (Light)
	{
		Light->SetIntensity(35000.f);
		Light->SetAttenuationRadius(2600.f);
		Light->SetLightColor(Color);
		Light->SetCastShadows(false);
		Flash->SetRootComponent(Light);
		Light->RegisterComponent();
	}

	UStaticMeshComponent* Sphere = NewObject<UStaticMeshComponent>(Flash);
	if (Sphere)
	{
		Sphere->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Sphere->SetCastShadow(false);
		Sphere->SetWorldScale3D(FVector(1.6f));
		if (UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere")))
		{
			Sphere->SetStaticMesh(Mesh);
		}
		if (UMaterialInterface* Mat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial")))
		{
			UMaterialInstanceDynamic* MID = UMaterialInstanceDynamic::Create(Mat, Sphere);
			MID->SetVectorParameterValue(TEXT("Color"), FLinearColor(1.f, 0.72f, 0.35f) * 6.f);
			Sphere->SetMaterial(0, MID);
		}
		Sphere->SetupAttachment(Flash->GetRootComponent());
		Sphere->RegisterComponent();
	}

	Flash->SetLifeSpan(0.14f);
}

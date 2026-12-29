#include "TargetShip.h"

#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "UObject/ConstructorHelpers.h"

ATargetShip::ATargetShip()
{
	PrimaryActorTick.bCanEverTick = true;

	HullMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("HullMesh"));
	HullMesh->SetCollisionProfileName(TEXT("BlockAllDynamic"));
	HullMesh->SetGenerateOverlapEvents(true);
	HullMesh->SetNotifyRigidBodyCollision(true);
	RootComponent = HullMesh;

	static ConstructorHelpers::FObjectFinder<UStaticMesh> VesperAsset(
		TEXT("/Game/Generated/Ships/Katuri_Vesper/SM_Katuri_Vesper/StaticMeshes/SM_Katuri_Vesper.SM_Katuri_Vesper"));
	if (VesperAsset.Succeeded())
	{
		HullMesh->SetStaticMesh(VesperAsset.Object);
	}

	HitFlashLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("HitFlashLight"));
	HitFlashLight->SetupAttachment(HullMesh);
	HitFlashLight->SetIntensity(0.f);
	HitFlashLight->SetAttenuationRadius(3600.f);
	HitFlashLight->SetLightColor(FLinearColor(1.0f, 0.45f, 0.25f));
	HitFlashLight->SetCastShadows(false);
}

void ATargetShip::BeginPlay()
{
	Super::BeginPlay();
	InitialTransform = GetActorTransform();
	CurrentHealth = MaxHealth;
	bDestroyed = false;
	AttachEnginePlumes();
}

void ATargetShip::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (HitFlashTimer > 0.f)
	{
		HitFlashTimer = FMath::Max(0.f, HitFlashTimer - DeltaTime);
		if (HitFlashLight)
		{
			HitFlashLight->SetIntensity((HitFlashTimer / 0.16f) * 45000.f);
		}
	}
}

void ATargetShip::AttachEnginePlumes()
{
	for (UStaticMeshComponent* Plume : ExhaustPlumes)
	{
		if (Plume)
		{
			Plume->DestroyComponent();
		}
	}
	ExhaustPlumes.Empty();

	if (!HullMesh || !HullMesh->GetStaticMesh())
	{
		return;
	}

	UStaticMesh* ConeMesh = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cone.Cone"));
	UMaterialInterface* BasicMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
	if (!ConeMesh || !BasicMat)
	{
		return;
	}

	const float ShipLen = FMath::Max(800.f, static_cast<float>(HullMesh->GetStaticMesh()->GetBoundingBox().GetSize().X));
	const float RadiusScale = FMath::Clamp(ShipLen / 1600.f, 0.45f, 6.f);

	for (const FName SocketName : HullMesh->GetAllSocketNames())
	{
		if (!SocketName.ToString().StartsWith(TEXT("Engine_")))
		{
			continue;
		}
		UStaticMeshComponent* Plume = NewObject<UStaticMeshComponent>(this);
		Plume->SetStaticMesh(ConeMesh);
		Plume->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Plume->SetCastShadow(false);
		Plume->SetupAttachment(HullMesh, SocketName);
		// Cone points along +Z; orient tip backward along socket +X (which points aft for Engine_* sockets).
		Plume->SetRelativeRotation(FRotator(-90.f, 0.f, 0.f));
		Plume->SetRelativeLocation(FVector(160.f * RadiusScale, 0.f, 0.f));
		Plume->SetRelativeScale3D(FVector(1.3f * RadiusScale, 1.3f * RadiusScale, 3.6f * RadiusScale));
		UMaterialInstanceDynamic* MID = UMaterialInstanceDynamic::Create(BasicMat, Plume);
		MID->SetVectorParameterValue(TEXT("Color"), FLinearColor(0.22f, 0.95f, 0.88f) * 4.f);
		Plume->SetMaterial(0, MID);
		Plume->RegisterComponent();
		ExhaustPlumes.Add(Plume);
	}
}

float ATargetShip::TakeDamage(float DamageAmount, const FDamageEvent& DamageEvent,
                              AController* EventInstigator, AActor* DamageCauser)
{
	const float Applied = Super::TakeDamage(DamageAmount, DamageEvent, EventInstigator, DamageCauser);
	if (bDestroyed || DamageAmount <= 0.f)
	{
		return 0.f;
	}

	CurrentHealth = FMath::Max(0.f, CurrentHealth - DamageAmount);
	HitFlashTimer = 0.16f;
	if (HitFlashLight)
	{
		HitFlashLight->SetIntensity(45000.f);
	}

	if (CurrentHealth <= 0.f)
	{
		bDestroyed = true;
		HullMesh->SetVisibility(false, true);
		HullMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		SpawnDestructionBurst();
	}
	return Applied;
}

void ATargetShip::ResetTarget()
{
	SetActorTransform(InitialTransform, false, nullptr, ETeleportType::ResetPhysics);
	CurrentHealth = MaxHealth;
	bDestroyed = false;
	HitFlashTimer = 0.f;
	if (HitFlashLight)
	{
		HitFlashLight->SetIntensity(0.f);
	}
	if (HullMesh)
	{
		HullMesh->SetCollisionProfileName(TEXT("BlockAllDynamic"));
		HullMesh->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
		HullMesh->SetVisibility(true, true);
	}
}

void ATargetShip::SpawnDestructionBurst() const
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AActor* Burst = World->SpawnActor<AActor>(AActor::StaticClass(), GetActorLocation(), FRotator::ZeroRotator, Params);
	if (!Burst)
	{
		return;
	}

	UPointLightComponent* Light = NewObject<UPointLightComponent>(Burst);
	Light->SetIntensity(120000.f);
	Light->SetAttenuationRadius(8000.f);
	Light->SetLightColor(FLinearColor(1.0f, 0.55f, 0.22f));
	Light->SetCastShadows(false);
	Burst->SetRootComponent(Light);
	Light->RegisterComponent();

	UStaticMeshComponent* Sphere = NewObject<UStaticMeshComponent>(Burst);
	Sphere->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Sphere->SetCastShadow(false);
	Sphere->SetWorldScale3D(FVector(12.f));
	if (UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere")))
	{
		Sphere->SetStaticMesh(Mesh);
	}
	if (UMaterialInterface* Mat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial")))
	{
		UMaterialInstanceDynamic* MID = UMaterialInstanceDynamic::Create(Mat, Sphere);
		MID->SetVectorParameterValue(TEXT("Color"), FLinearColor(1.0f, 0.48f, 0.14f) * 8.f);
		Sphere->SetMaterial(0, MID);
	}
	Sphere->SetupAttachment(Burst->GetRootComponent());
	Sphere->RegisterComponent();

	Burst->SetLifeSpan(0.45f);
}

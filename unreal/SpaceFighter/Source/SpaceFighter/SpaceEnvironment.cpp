#include "SpaceEnvironment.h"

#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "UObject/ConstructorHelpers.h"

ASpaceEnvironment::ASpaceEnvironment()
{
	PrimaryActorTick.bCanEverTick = true;

	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;

	SkyDome = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("SkyDome"));
	SkyDome->SetupAttachment(Root);
	SkyDome->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	SkyDome->SetCastShadow(false);
	SkyDome->SetRelativeScale3D(FVector(4200.f));

	PlanetMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("SiriusPrime"));
	PlanetMesh->SetupAttachment(Root);
	PlanetMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	PlanetMesh->SetCastShadow(false);

	AtmosphereMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("AtmosphereHalo"));
	AtmosphereMesh->SetupAttachment(PlanetMesh);
	AtmosphereMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	AtmosphereMesh->SetCastShadow(false);
	AtmosphereMesh->SetRelativeScale3D(FVector(1.065f));

	MoonMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("SiriusMoon"));
	MoonMesh->SetupAttachment(Root);
	MoonMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	MoonMesh->SetCastShadow(false);

	SaturnRingsMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("SaturnRings"));
	SaturnRingsMesh->SetupAttachment(Root);
	SaturnRingsMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	SaturnRingsMesh->SetCastShadow(false);
	SaturnRingsMesh->SetVisibility(false);

	JumpPointDisc = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("JumpPointDisc"));
	JumpPointDisc->SetupAttachment(Root);
	JumpPointDisc->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	JumpPointDisc->SetCastShadow(false);
	JumpPointDisc->SetVisibility(false);

	PlanetRimLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("PlanetRimLight"));
	PlanetRimLight->SetupAttachment(Root);
	PlanetRimLight->SetCastShadows(false);
	PlanetRimLight->SetIntensity(4200000.f);
	PlanetRimLight->SetAttenuationRadius(180000.f);
	PlanetRimLight->SetLightColor(FLinearColor(0.24f, 0.86f, 0.98f));

	auto MakeStarLayer = [this](const TCHAR* Name) -> UInstancedStaticMeshComponent*
	{
		UInstancedStaticMeshComponent* ISM = CreateDefaultSubobject<UInstancedStaticMeshComponent>(Name);
		ISM->SetupAttachment(Root);
		ISM->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		ISM->SetCastShadow(false);
		ISM->SetMobility(EComponentMobility::Movable);
		return ISM;
	};
	StarsWhite = MakeStarLayer(TEXT("StarsWhite"));
	StarsBlue = MakeStarLayer(TEXT("StarsBlue"));
	StarsGold = MakeStarLayer(TEXT("StarsGold"));

	static ConstructorHelpers::FObjectFinder<UStaticMesh> SphereAsset(
		TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	if (SphereAsset.Succeeded())
	{
		SkyDome->SetStaticMesh(SphereAsset.Object);
		PlanetMesh->SetStaticMesh(SphereAsset.Object);
		AtmosphereMesh->SetStaticMesh(SphereAsset.Object);
		MoonMesh->SetStaticMesh(SphereAsset.Object);
		StarsWhite->SetStaticMesh(SphereAsset.Object);
		StarsBlue->SetStaticMesh(SphereAsset.Object);
		StarsGold->SetStaticMesh(SphereAsset.Object);
	}

	static ConstructorHelpers::FObjectFinder<UStaticMesh> PlaneAsset(
		TEXT("/Engine/BasicShapes/Plane.Plane"));
	if (PlaneAsset.Succeeded())
	{
		SaturnRingsMesh->SetStaticMesh(PlaneAsset.Object);
		JumpPointDisc->SetStaticMesh(PlaneAsset.Object);
	}
}

void ASpaceEnvironment::BuildStarfield()
{
	StarsWhite->ClearInstances();
	StarsBlue->ClearInstances();
	StarsGold->ClearInstances();

	FRandomStream Rng(20261229);

	// ~1,400 crisp outer-shell stars (radius 145k - 190k cm).
	for (int32 i = 0; i < 1400; ++i)
	{
		const FVector Dir = Rng.VRand();
		const float Dist = Rng.FRandRange(145000.f, 190000.f);
		const float Size = (i < 110) ? Rng.FRandRange(4.2f, 7.8f) : Rng.FRandRange(1.8f, 3.6f);
		const FTransform Xform(FRotator::ZeroRotator, Dir * Dist, FVector(Size));
		const float Tint = Rng.FRand();
		if (Tint < 0.24f) StarsBlue->AddInstance(Xform);
		else if (Tint > 0.84f) StarsGold->AddInstance(Xform);
		else StarsWhite->AddInstance(Xform);
	}

	// ~260 deep parallax stars beneath the combat plane (Z = -5500 .. -28000 cm).
	for (int32 i = 0; i < 260; ++i)
	{
		const FVector Pos(Rng.FRandRange(-140000.f, 140000.f),
		                  Rng.FRandRange(-140000.f, 140000.f),
		                  Rng.FRandRange(-28000.f, -5500.f));
		const float Size = Rng.FRandRange(1.2f, 2.9f);
		const FTransform Xform(FRotator::ZeroRotator, Pos, FVector(Size));
		const float Tint = Rng.FRand();
		if (Tint < 0.30f) StarsBlue->AddInstance(Xform);
		else if (Tint > 0.86f) StarsGold->AddInstance(Xform);
		else StarsWhite->AddInstance(Xform);
	}
}

void ASpaceEnvironment::BeginPlay()
{
	Super::BeginPlay();

	if (UMaterialInterface* SkyMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materials/M_SpaceBackdrop.M_SpaceBackdrop")))
	{
		SkyDome->SetMaterial(0, SkyMat);
	}
	if (UMaterialInterface* PlanetMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materials/M_SiriusPrime.M_SiriusPrime")))
	{
		PlanetMID = UMaterialInstanceDynamic::Create(PlanetMat, PlanetMesh);
		PlanetMesh->SetMaterial(0, PlanetMID);
	}
	if (UMaterialInterface* AtmoMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materials/M_PlanetAtmosphere.M_PlanetAtmosphere")))
	{
		AtmosphereMID = UMaterialInstanceDynamic::Create(AtmoMat, AtmosphereMesh);
		AtmosphereMesh->SetMaterial(0, AtmosphereMID);
	}
	if (UMaterialInterface* RingsMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materials/M_SaturnRings.M_SaturnRings")))
	{
		SaturnRingsMesh->SetMaterial(0, RingsMat);
	}
	if (UMaterialInterface* MoonMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materials/M_Moon.M_Moon")))
	{
		MoonMesh->SetMaterial(0, MoonMat);
	}
	if (UMaterialInterface* StarMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materials/M_StarPoint.M_StarPoint")))
	{
		auto ApplyStarColor = [StarMat](UInstancedStaticMeshComponent* ISM, const FLinearColor& Color)
		{
			UMaterialInstanceDynamic* MID = UMaterialInstanceDynamic::Create(StarMat, ISM);
			MID->SetVectorParameterValue(TEXT("StarColor"), Color);
			ISM->SetMaterial(0, MID);
		};
		ApplyStarColor(StarsWhite, FLinearColor(0.95f, 0.97f, 1.0f));
		ApplyStarColor(StarsBlue, FLinearColor(0.58f, 0.86f, 1.0f));
		ApplyStarColor(StarsGold, FLinearColor(1.0f, 0.86f, 0.62f));
	}
	if (UMaterialInterface* PortalMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materials/M_WarpPortal.M_WarpPortal")))
	{
		JumpPointMID = UMaterialInstanceDynamic::Create(PortalMat, JumpPointDisc);
		JumpPointMID->SetVectorParameterValue(TEXT("PortalColor"), FLinearColor(1.0f, 0.82f, 0.28f));
		JumpPointMID->SetScalarParameterValue(TEXT("RingPos"), 0.34f);
		JumpPointMID->SetScalarParameterValue(TEXT("Intensity"), 1.0f);
		JumpPointDisc->SetMaterial(0, JumpPointMID);
	}

	BuildStarfield();
	SetSectorVisuals(1);
}

void ASpaceEnvironment::ApplyPlanetAppearance(const TCHAR* TexturePath, float CloudStrength,
                                              const FLinearColor& RimColor, const FLinearColor& AtmoColor)
{
	if (PlanetMID)
	{
		if (UTexture2D* Tex = LoadObject<UTexture2D>(nullptr, TexturePath))
		{
			PlanetMID->SetTextureParameterValue(TEXT("SurfaceTex"), Tex);
		}
		PlanetMID->SetScalarParameterValue(TEXT("CloudStrength"), CloudStrength);
		PlanetMID->SetVectorParameterValue(TEXT("RimColor"), RimColor);
	}
	if (AtmosphereMID)
	{
		AtmosphereMID->SetVectorParameterValue(TEXT("AtmosphereColor"), AtmoColor);
	}
	PlanetRimLight->SetLightColor(RimColor);
}

void ASpaceEnvironment::SetSectorVisuals(int32 MissionNumber)
{
	const float Scale = PlanetRadiusCm / 50.f;
	SaturnRingsMesh->SetVisibility(false);
	MoonMesh->SetVisibility(false);
	PlanetMesh->SetVisibility(true);
	AtmosphereMesh->SetVisibility(true);

	if (MissionNumber == 3)
	{
		ApplyPlanetAppearance(TEXT("/Game/Textures/T_SiriusPrime_Color.T_SiriusPrime_Color"), 0.60f,
		                      FLinearColor(0.16f, 0.82f, 0.98f), FLinearColor(0.16f, 0.78f, 0.95f));
		PlanetMesh->SetWorldLocation(FVector(-120000.f, -80000.f, -45000.f));
		PlanetMesh->SetWorldScale3D(FVector(Scale * 0.72f));
		PlanetMesh->SetRelativeRotation(FRotator(62.f, 25.f, 0.f));
		PlanetRimLight->SetWorldLocation(FVector(-90000.f, -55000.f, -20000.f));
		PlanetRimLight->SetIntensity(2200000.f);
	}
	else if (MissionNumber == 4 || MissionNumber == 5)
	{
		ApplyPlanetAppearance(TEXT("/Game/Textures/T_Mars_Color.T_Mars_Color"), 0.02f,
		                      FLinearColor(0.95f, 0.28f, 0.16f), FLinearColor(0.90f, 0.22f, 0.14f));
		PlanetMesh->SetWorldLocation(FVector(-105000.f, 72000.f, -50000.f));
		PlanetMesh->SetWorldScale3D(FVector(Scale * 0.58f));
		PlanetMesh->SetRelativeRotation(FRotator(52.f, -15.f, 0.f));
		PlanetRimLight->SetWorldLocation(FVector(-60000.f, 42000.f, -18000.f));
		PlanetRimLight->SetIntensity(2100000.f);
	}
	else if (MissionNumber == 6)
	{
		const FVector Pos(18000.f, -8000.f, -32000.f);
		ApplyPlanetAppearance(TEXT("/Game/Textures/T_Tarymar_Color.T_Tarymar_Color"), 0.48f,
		                      FLinearColor(0.20f, 0.92f, 0.72f), FLinearColor(0.18f, 0.86f, 0.68f));
		PlanetMesh->SetWorldLocation(Pos);
		PlanetMesh->SetWorldScale3D(FVector(Scale * 1.04f));
		PlanetMesh->SetRelativeRotation(FRotator(58.f, -18.f, 0.f));
		MoonMesh->SetVisibility(true);
		MoonMesh->SetWorldLocation(Pos + FVector(-30000.f, 22000.f, -6000.f));
		MoonMesh->SetWorldScale3D(FVector((PlanetRadiusCm * 0.20f) / 50.f));
		PlanetRimLight->SetWorldLocation(Pos + FVector(-34000.f, 20000.f, 12000.f));
		PlanetRimLight->SetIntensity(2500000.f);
	}
	else if (MissionNumber == 7)
	{
		const FVector Pos(26000.f, -4000.f, -34000.f);
		ApplyPlanetAppearance(TEXT("/Game/Textures/T_Centauri_Color.T_Centauri_Color"), 0.24f,
		                      FLinearColor(0.28f, 0.78f, 1.0f), FLinearColor(0.24f, 0.72f, 0.98f));
		PlanetMesh->SetWorldLocation(Pos);
		PlanetMesh->SetWorldScale3D(FVector(Scale * 1.04f));
		PlanetMesh->SetRelativeRotation(FRotator(65.f, 32.f, 0.f));
		PlanetRimLight->SetWorldLocation(Pos + FVector(-36000.f, 22000.f, 12000.f));
		PlanetRimLight->SetIntensity(2500000.f);
	}
	else if (MissionNumber == 8)
	{
		const FVector Pos(4000.f, 6000.f, -44000.f);
		ApplyPlanetAppearance(TEXT("/Game/Textures/T_Saturn_Color.T_Saturn_Color"), 0.06f,
		                      FLinearColor(0.96f, 0.82f, 0.48f), FLinearColor(0.92f, 0.76f, 0.42f));
		PlanetMesh->SetWorldLocation(Pos);
		PlanetMesh->SetWorldScale3D(FVector(Scale * 0.88f));
		PlanetMesh->SetRelativeRotation(FRotator(72.f, 15.f, 0.f));
		SaturnRingsMesh->SetVisibility(true);
		SaturnRingsMesh->SetWorldLocation(Pos);
		SaturnRingsMesh->SetWorldRotation(FRotator(24.f, 18.f, 28.f));
		SaturnRingsMesh->SetWorldScale3D(FVector(Scale * 0.88f * 2.25f));
		PlanetRimLight->SetWorldLocation(Pos + FVector(-36000.f, -24000.f, 14000.f));
		PlanetRimLight->SetIntensity(2500000.f);
	}
	else if (MissionNumber == 9)
	{
		const FVector Pos(22000.f, 14000.f, -32000.f);
		ApplyPlanetAppearance(TEXT("/Game/Textures/T_Mars_Color.T_Mars_Color"), 0.05f,
		                      FLinearColor(0.96f, 0.48f, 0.24f), FLinearColor(0.92f, 0.40f, 0.18f));
		PlanetMesh->SetWorldLocation(Pos);
		PlanetMesh->SetWorldScale3D(FVector(Scale * 0.98f));
		PlanetMesh->SetRelativeRotation(FRotator(62.f, -25.f, 0.f));
		MoonMesh->SetVisibility(true);
		MoonMesh->SetWorldLocation(Pos + FVector(-28000.f, -20000.f, -5000.f));
		MoonMesh->SetWorldScale3D(FVector((PlanetRadiusCm * 0.14f) / 50.f));
		PlanetRimLight->SetWorldLocation(Pos + FVector(-34000.f, -22000.f, 12000.f));
		PlanetRimLight->SetIntensity(2500000.f);
	}
	else if (MissionNumber == 10)
	{
		const FVector Pos(24000.f, -12000.f, -32000.f);
		ApplyPlanetAppearance(TEXT("/Game/Textures/T_Earth_Color.T_Earth_Color"), 0.68f,
		                      FLinearColor(0.24f, 0.74f, 1.0f), FLinearColor(0.22f, 0.68f, 1.0f));
		PlanetMesh->SetWorldLocation(Pos);
		PlanetMesh->SetWorldScale3D(FVector(Scale * 1.06f));
		PlanetMesh->SetRelativeRotation(FRotator(58.f, 40.f, 0.f));
		MoonMesh->SetVisibility(true);
		MoonMesh->SetWorldLocation(Pos + FVector(-32000.f, 26000.f, -5000.f));
		MoonMesh->SetWorldScale3D(FVector((PlanetRadiusCm * 0.26f) / 50.f));
		PlanetRimLight->SetWorldLocation(Pos + FVector(-36000.f, 22000.f, 12000.f));
		PlanetRimLight->SetIntensity(2600000.f);
	}
	else
	{
		ApplyPlanetAppearance(TEXT("/Game/Textures/T_SiriusPrime_Color.T_SiriusPrime_Color"), 0.65f,
		                      FLinearColor(0.16f, 0.82f, 0.98f), FLinearColor(0.16f, 0.78f, 0.95f));
		PlanetMesh->SetWorldLocation(PlanetLocation);
		PlanetMesh->SetWorldScale3D(FVector(Scale));
		PlanetMesh->SetRelativeRotation(FRotator(62.f, 25.f, 0.f));
		MoonMesh->SetVisibility(true);
		MoonMesh->SetWorldLocation(PlanetLocation + FVector(32000.f, 20000.f, -6000.f));
		MoonMesh->SetWorldScale3D(FVector((PlanetRadiusCm * 0.24f) / 50.f));
		PlanetRimLight->SetWorldLocation(PlanetLocation + FVector(38000.f, -24000.f, 12000.f));
		PlanetRimLight->SetIntensity(2400000.f);
	}
}

void ASpaceEnvironment::SetJumpPoint(bool bVisible, const FVector& Location, FLinearColor Color)
{
	JumpPointDisc->SetVisibility(bVisible);
	JumpPointDisc->SetWorldLocation(FVector(Location.X, Location.Y, -25.f));
	JumpPointDisc->SetWorldScale3D(FVector(85.f, 85.f, 1.f));
	if (JumpPointMID)
	{
		JumpPointMID->SetVectorParameterValue(TEXT("PortalColor"), Color);
	}
}

void ASpaceEnvironment::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	PulseTime += DeltaTime;
	if (JumpPointDisc->IsVisible())
	{
		if (UMaterialInstanceDynamic* MID = Cast<UMaterialInstanceDynamic>(JumpPointDisc->GetMaterial(0)))
		{
			const float Ring = 0.28f + 0.12f * (0.5f + 0.5f * FMath::Sin(PulseTime * 2.4f));
			MID->SetScalarParameterValue(TEXT("RingPos"), Ring);
			MID->SetScalarParameterValue(TEXT("Intensity"), 0.90f + 0.25f * FMath::Sin(PulseTime * 3.8f));
		}
	}
	PlanetMesh->AddLocalRotation(FRotator(0.f, DeltaTime * 0.45f, 0.f));
}

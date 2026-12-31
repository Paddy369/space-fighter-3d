#include "SpaceEnvironment.h"

#include "Components/AudioComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Sound/SoundBase.h"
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

	CloudMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("CloudLayer"));
	CloudMesh->SetupAttachment(PlanetMesh);
	CloudMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	CloudMesh->SetCastShadow(false);
	CloudMesh->SetRelativeScale3D(FVector(1.018f));
	CloudMesh->SetVisibility(false);

	AtmosphereMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("AtmosphereHalo"));
	AtmosphereMesh->SetupAttachment(PlanetMesh);
	AtmosphereMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	AtmosphereMesh->SetCastShadow(false);
	AtmosphereMesh->SetRelativeScale3D(FVector(1.068f));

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

	SunCoronaMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("SunCorona"));
	SunCoronaMesh->SetupAttachment(Root);
	SunCoronaMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	SunCoronaMesh->SetCastShadow(false);
	SunCoronaMesh->SetWorldLocation(FVector(96000.f, -88000.f, -18000.f));
	SunCoronaMesh->SetWorldRotation(FRotator(58.f, 138.f, 0.f));
	SunCoronaMesh->SetWorldScale3D(FVector(460.f, 460.f, 1.f));

	PlanetRimLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("PlanetRimLight"));
	PlanetRimLight->SetupAttachment(Root);
	PlanetRimLight->SetCastShadows(false);
	PlanetRimLight->SetIntensity(4500000.f);
	PlanetRimLight->SetAttenuationRadius(190000.f);
	PlanetRimLight->SetLightColor(FLinearColor(0.24f, 0.86f, 1.0f));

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
		CloudMesh->SetStaticMesh(SphereAsset.Object);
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
		SunCoronaMesh->SetStaticMesh(PlaneAsset.Object);

		// 5 wide parallax nebula cloud sheets beneath the combat plane for rich 2.5D depth.
		static const FVector Offsets[5] = {
			FVector(-42000.f, -26000.f, -14000.f),
			FVector( 38000.f,  18000.f, -16500.f),
			FVector( -4000.f,  46000.f, -19000.f),
			FVector( 48000.f, -34000.f, -22000.f),
			FVector(-12000.f,   4000.f, -26000.f),
		};
		static const float Scales[5] = { 1250.f, 1180.f, 1400.f, 1320.f, 1650.f };
		static const float Yaws[5] = { 18.f, -42.f, 65.f, 128.f, -15.f };
		for (int32 i = 0; i < 5; ++i)
		{
			UStaticMeshComponent* Sheet = CreateDefaultSubobject<UStaticMeshComponent>(
				*FString::Printf(TEXT("NebulaPlane_%d"), i));
			Sheet->SetupAttachment(Root);
			Sheet->SetStaticMesh(PlaneAsset.Object);
			Sheet->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Sheet->SetCastShadow(false);
			Sheet->SetRelativeLocation(Offsets[i]);
			Sheet->SetRelativeRotation(FRotator(0.f, Yaws[i], 0.f));
			Sheet->SetRelativeScale3D(FVector(Scales[i], Scales[i] * 0.78f, 1.f));
			NebulaPlanes.Add(Sheet);
		}
	}
}

void ASpaceEnvironment::BuildStarfield()
{
	StarsWhite->ClearInstances();
	StarsBlue->ClearInstances();
	StarsGold->ClearInstances();

	FRandomStream Rng(20261231);

	// 1,600 crisp pinpoint outer-shell stars (smaller, cleaner stars than chunky dots!).
	for (int32 i = 0; i < 1600; ++i)
	{
		const FVector Dir = Rng.VRand();
		const float Dist = Rng.FRandRange(148000.f, 192000.f);
		const float Size = (i < 85) ? Rng.FRandRange(2.4f, 4.1f) : Rng.FRandRange(0.75f, 1.95f);
		const FTransform Xform(FRotator::ZeroRotator, Dir * Dist, FVector(Size));
		const float Tint = Rng.FRand();
		if (Tint < 0.28f) StarsBlue->AddInstance(Xform);
		else if (Tint > 0.80f) StarsGold->AddInstance(Xform);
		else StarsWhite->AddInstance(Xform);
	}

	// 420 subtle parallax stars beneath the combat plane (Z = -5200 .. -29000 cm).
	for (int32 i = 0; i < 420; ++i)
	{
		const FVector Pos(Rng.FRandRange(-145000.f, 145000.f),
		                  Rng.FRandRange(-145000.f, 145000.f),
		                  Rng.FRandRange(-29000.f, -5200.f));
		const float Size = Rng.FRandRange(0.65f, 1.7f);
		const FTransform Xform(FRotator::ZeroRotator, Pos, FVector(Size));
		const float Tint = Rng.FRand();
		if (Tint < 0.34f) StarsBlue->AddInstance(Xform);
		else if (Tint > 0.82f) StarsGold->AddInstance(Xform);
		else StarsWhite->AddInstance(Xform);
	}
}

void ASpaceEnvironment::BeginPlay()
{
	Super::BeginPlay();

	if (UMaterialInterface* SkyMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materials/M_SpaceBackdrop.M_SpaceBackdrop")))
	{
		SkyMID = UMaterialInstanceDynamic::Create(SkyMat, SkyDome);
		SkyDome->SetMaterial(0, SkyMID);
	}
	if (UMaterialInterface* PlanetMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materials/M_SiriusPrime.M_SiriusPrime")))
	{
		PlanetMID = UMaterialInstanceDynamic::Create(PlanetMat, PlanetMesh);
		PlanetMesh->SetMaterial(0, PlanetMID);
	}
	if (UMaterialInterface* CloudMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materials/M_PlanetClouds.M_PlanetClouds")))
	{
		CloudMID = UMaterialInstanceDynamic::Create(CloudMat, CloudMesh);
		CloudMesh->SetMaterial(0, CloudMID);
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
		ApplyStarColor(StarsWhite, FLinearColor(0.96f, 0.98f, 1.0f));
		ApplyStarColor(StarsBlue, FLinearColor(0.48f, 0.84f, 1.0f));
		ApplyStarColor(StarsGold, FLinearColor(1.0f, 0.84f, 0.56f));
	}
	if (UMaterialInterface* SunMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materials/M_StarCorona.M_StarCorona")))
	{
		SunCoronaMID = UMaterialInstanceDynamic::Create(SunMat, SunCoronaMesh);
		SunCoronaMesh->SetMaterial(0, SunCoronaMID);
	}
	NebulaMIDs.Empty();
	if (UMaterialInterface* NebMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materials/M_NebulaCloud.M_NebulaCloud")))
	{
		for (UStaticMeshComponent* Sheet : NebulaPlanes)
		{
			UMaterialInstanceDynamic* MID = UMaterialInstanceDynamic::Create(NebMat, Sheet);
			Sheet->SetMaterial(0, MID);
			NebulaMIDs.Add(MID);
		}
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

	// Subtle looping deep-space ambient bed
	if (GetWorld() && GetWorld()->AllowAudioPlayback())
	{
		if (USoundBase* Amb = LoadObject<USoundBase>(nullptr, TEXT("/Game/Audio/SFX_AmbientSpace.SFX_AmbientSpace")))
		{
			AmbientAudio = UGameplayStatics::SpawnSound2D(GetWorld(), Amb, 0.16f, 1.0f, 0.f, nullptr, false, true);
		}
	}
}

void ASpaceEnvironment::ApplySectorBackdrop(const TCHAR* SkyTexPath, const FLinearColor& SkyTint, float Brightness,
                                            const FLinearColor& NebulaA, const FLinearColor& NebulaB,
                                            const FLinearColor& SunColor)
{
	if (SkyMID)
	{
		if (UTexture2D* SkyTex = LoadObject<UTexture2D>(nullptr, SkyTexPath))
		{
			SkyMID->SetTextureParameterValue(TEXT("SkyTex"), SkyTex);
		}
		SkyMID->SetVectorParameterValue(TEXT("SkyTint"), SkyTint);
		SkyMID->SetScalarParameterValue(TEXT("SkyBrightness"), Brightness);
	}
	for (int32 i = 0; i < NebulaMIDs.Num(); ++i)
	{
		if (!NebulaMIDs[i]) continue;
		const FLinearColor Col = (i & 1) == 0 ? NebulaA : NebulaB;
		NebulaMIDs[i]->SetVectorParameterValue(TEXT("CloudColor"), Col);
		NebulaMIDs[i]->SetScalarParameterValue(TEXT("Opacity"), 0.42f + 0.08f * (i % 3));
	}
	if (SunCoronaMID)
	{
		SunCoronaMID->SetVectorParameterValue(TEXT("CoronaColor"), SunColor);
	}
}

void ASpaceEnvironment::ApplyPlanetAppearance(const TCHAR* TexturePath, const TCHAR* CloudTexPath,
                                              float CloudOpacity, float NightStrength, float OceanGloss,
                                              const FLinearColor& RimColor, const FLinearColor& AtmoColor)
{
	if (PlanetMID)
	{
		if (UTexture2D* Tex = LoadObject<UTexture2D>(nullptr, TexturePath))
		{
			PlanetMID->SetTextureParameterValue(TEXT("SurfaceTex"), Tex);
		}
		PlanetMID->SetScalarParameterValue(TEXT("NightStrength"), NightStrength);
		PlanetMID->SetScalarParameterValue(TEXT("OceanGloss"), OceanGloss);
		PlanetMID->SetVectorParameterValue(TEXT("RimColor"), RimColor);
	}
	if (CloudTexPath && CloudOpacity > 0.01f && CloudMID)
	{
		CloudMesh->SetVisibility(true);
		if (UTexture2D* CTex = LoadObject<UTexture2D>(nullptr, CloudTexPath))
		{
			CloudMID->SetTextureParameterValue(TEXT("CloudTex"), CTex);
		}
		CloudMID->SetScalarParameterValue(TEXT("CloudOpacity"), CloudOpacity);
	}
	else
	{
		CloudMesh->SetVisibility(false);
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
		ApplySectorBackdrop(TEXT("/Game/Textures/T_Sky_SiriusNebula.T_Sky_SiriusNebula"),
		                    FLinearColor(0.95f, 1.0f, 1.12f), 1.32f,
		                    FLinearColor(0.14f, 0.56f, 1.0f), FLinearColor(0.56f, 0.22f, 0.96f),
		                    FLinearColor(0.62f, 0.88f, 1.0f));
		ApplyPlanetAppearance(TEXT("/Game/Textures/T_SiriusPrime_Color.T_SiriusPrime_Color"),
		                      TEXT("/Game/Textures/T_SiriusPrime_Clouds.T_SiriusPrime_Clouds"),
		                      0.42f, 0.30f, 0.65f,
		                      FLinearColor(0.16f, 0.84f, 1.0f), FLinearColor(0.16f, 0.78f, 1.0f));
		PlanetMesh->SetWorldLocation(FVector(-120000.f, -80000.f, -45000.f));
		PlanetMesh->SetWorldScale3D(FVector(Scale * 0.72f));
		PlanetMesh->SetRelativeRotation(FRotator(62.f, 25.f, 0.f));
		PlanetRimLight->SetWorldLocation(FVector(-90000.f, -55000.f, -20000.f));
		PlanetRimLight->SetIntensity(2400000.f);
	}
	else if (MissionNumber == 4 || MissionNumber == 5)
	{
		ApplySectorBackdrop(TEXT("/Game/Textures/T_Sky_CrimsonRift.T_Sky_CrimsonRift"),
		                    FLinearColor(1.08f, 0.92f, 0.96f), 1.35f,
		                    FLinearColor(1.0f, 0.24f, 0.14f), FLinearColor(0.88f, 0.20f, 0.58f),
		                    FLinearColor(1.0f, 0.56f, 0.26f));
		ApplyPlanetAppearance(TEXT("/Game/Textures/T_Mars_Color.T_Mars_Color"),
		                      nullptr, 0.0f, 0.0f, 0.05f,
		                      FLinearColor(0.98f, 0.34f, 0.18f), FLinearColor(0.94f, 0.26f, 0.14f));
		PlanetMesh->SetWorldLocation(FVector(-105000.f, 72000.f, -50000.f));
		PlanetMesh->SetWorldScale3D(FVector(Scale * 0.62f));
		PlanetMesh->SetRelativeRotation(FRotator(52.f, -15.f, 0.f));
		PlanetRimLight->SetWorldLocation(FVector(-60000.f, 42000.f, -18000.f));
		PlanetRimLight->SetIntensity(2200000.f);
	}
	else if (MissionNumber == 6)
	{
		ApplySectorBackdrop(TEXT("/Game/Textures/T_Sky_EmeraldVeil.T_Sky_EmeraldVeil"),
		                    FLinearColor(0.92f, 1.08f, 1.02f), 1.32f,
		                    FLinearColor(0.10f, 0.92f, 0.64f), FLinearColor(0.20f, 0.68f, 1.0f),
		                    FLinearColor(0.76f, 1.0f, 0.72f));
		const FVector Pos(18000.f, -8000.f, -32000.f);
		ApplyPlanetAppearance(TEXT("/Game/Textures/T_Tarymar_Color.T_Tarymar_Color"),
		                      TEXT("/Game/Textures/T_SiriusPrime_Clouds.T_SiriusPrime_Clouds"),
		                      0.36f, 0.12f, 0.62f,
		                      FLinearColor(0.20f, 0.94f, 0.74f), FLinearColor(0.18f, 0.88f, 0.70f));
		PlanetMesh->SetWorldLocation(Pos);
		PlanetMesh->SetWorldScale3D(FVector(Scale * 1.04f));
		PlanetMesh->SetRelativeRotation(FRotator(58.f, -18.f, 0.f));
		MoonMesh->SetVisibility(true);
		MoonMesh->SetWorldLocation(Pos + FVector(-30000.f, 22000.f, -6000.f));
		MoonMesh->SetWorldScale3D(FVector((PlanetRadiusCm * 0.20f) / 50.f));
		PlanetRimLight->SetWorldLocation(Pos + FVector(-34000.f, 20000.f, 12000.f));
		PlanetRimLight->SetIntensity(2700000.f);
	}
	else if (MissionNumber == 7)
	{
		ApplySectorBackdrop(TEXT("/Game/Textures/T_Sky_EmeraldVeil.T_Sky_EmeraldVeil"),
		                    FLinearColor(0.88f, 1.04f, 1.12f), 1.28f,
		                    FLinearColor(0.14f, 0.72f, 1.0f), FLinearColor(0.96f, 0.74f, 0.24f),
		                    FLinearColor(0.74f, 0.92f, 1.0f));
		const FVector Pos(26000.f, -4000.f, -34000.f);
		ApplyPlanetAppearance(TEXT("/Game/Textures/T_Centauri_Color.T_Centauri_Color"),
		                      nullptr, 0.0f, 0.0f, 0.12f,
		                      FLinearColor(0.28f, 0.82f, 1.0f), FLinearColor(0.24f, 0.76f, 1.0f));
		PlanetMesh->SetWorldLocation(Pos);
		PlanetMesh->SetWorldScale3D(FVector(Scale * 1.04f));
		PlanetMesh->SetRelativeRotation(FRotator(65.f, 32.f, 0.f));
		PlanetRimLight->SetWorldLocation(Pos + FVector(-36000.f, 22000.f, 12000.f));
		PlanetRimLight->SetIntensity(2700000.f);
	}
	else if (MissionNumber == 8)
	{
		ApplySectorBackdrop(TEXT("/Game/Textures/T_Sky_SaturnGold.T_Sky_SaturnGold"),
		                    FLinearColor(1.06f, 1.0f, 0.92f), 1.30f,
		                    FLinearColor(1.0f, 0.68f, 0.22f), FLinearColor(0.36f, 0.42f, 0.92f),
		                    FLinearColor(1.0f, 0.88f, 0.56f));
		const FVector Pos(4000.f, 6000.f, -44000.f);
		ApplyPlanetAppearance(TEXT("/Game/Textures/T_Saturn_Color.T_Saturn_Color"),
		                      nullptr, 0.0f, 0.0f, 0.08f,
		                      FLinearColor(1.0f, 0.84f, 0.50f), FLinearColor(0.96f, 0.78f, 0.42f));
		PlanetMesh->SetWorldLocation(Pos);
		PlanetMesh->SetWorldScale3D(FVector(Scale * 0.88f));
		PlanetMesh->SetRelativeRotation(FRotator(72.f, 15.f, 0.f));
		SaturnRingsMesh->SetVisibility(true);
		SaturnRingsMesh->SetWorldLocation(Pos);
		SaturnRingsMesh->SetWorldRotation(FRotator(24.f, 18.f, 28.f));
		SaturnRingsMesh->SetWorldScale3D(FVector(Scale * 0.88f * 2.25f));
		PlanetRimLight->SetWorldLocation(Pos + FVector(-36000.f, -24000.f, 14000.f));
		PlanetRimLight->SetIntensity(2700000.f);
	}
	else if (MissionNumber == 9)
	{
		ApplySectorBackdrop(TEXT("/Game/Textures/T_Sky_SaturnGold.T_Sky_SaturnGold"),
		                    FLinearColor(1.08f, 0.94f, 0.88f), 1.32f,
		                    FLinearColor(1.0f, 0.42f, 0.16f), FLinearColor(0.96f, 0.76f, 0.24f),
		                    FLinearColor(1.0f, 0.66f, 0.34f));
		const FVector Pos(22000.f, 14000.f, -32000.f);
		ApplyPlanetAppearance(TEXT("/Game/Textures/T_Mars_Color.T_Mars_Color"),
		                      nullptr, 0.0f, 0.0f, 0.05f,
		                      FLinearColor(1.0f, 0.50f, 0.24f), FLinearColor(0.96f, 0.42f, 0.18f));
		PlanetMesh->SetWorldLocation(Pos);
		PlanetMesh->SetWorldScale3D(FVector(Scale * 0.98f));
		PlanetMesh->SetRelativeRotation(FRotator(62.f, -25.f, 0.f));
		MoonMesh->SetVisibility(true);
		MoonMesh->SetWorldLocation(Pos + FVector(-28000.f, -20000.f, -5000.f));
		MoonMesh->SetWorldScale3D(FVector((PlanetRadiusCm * 0.14f) / 50.f));
		PlanetRimLight->SetWorldLocation(Pos + FVector(-34000.f, -22000.f, 12000.f));
		PlanetRimLight->SetIntensity(2700000.f);
	}
	else if (MissionNumber == 10)
	{
		ApplySectorBackdrop(TEXT("/Game/Textures/T_Sky_SolDeep.T_Sky_SolDeep"),
		                    FLinearColor(0.96f, 1.0f, 1.12f), 1.34f,
		                    FLinearColor(0.24f, 0.58f, 1.0f), FLinearColor(0.54f, 0.26f, 0.96f),
		                    FLinearColor(1.0f, 0.94f, 0.78f));
		const FVector Pos(24000.f, -12000.f, -32000.f);
		ApplyPlanetAppearance(TEXT("/Game/Textures/T_Earth_Color.T_Earth_Color"),
		                      TEXT("/Game/Textures/T_Earth_Clouds.T_Earth_Clouds"),
		                      0.46f, 0.85f, 0.78f,
		                      FLinearColor(0.24f, 0.76f, 1.0f), FLinearColor(0.22f, 0.70f, 1.0f));
		PlanetMesh->SetWorldLocation(Pos);
		PlanetMesh->SetWorldScale3D(FVector(Scale * 1.06f));
		PlanetMesh->SetRelativeRotation(FRotator(58.f, 40.f, 0.f));
		MoonMesh->SetVisibility(true);
		MoonMesh->SetWorldLocation(Pos + FVector(-32000.f, 26000.f, -5000.f));
		MoonMesh->SetWorldScale3D(FVector((PlanetRadiusCm * 0.26f) / 50.f));
		PlanetRimLight->SetWorldLocation(Pos + FVector(-36000.f, 22000.f, 12000.f));
		PlanetRimLight->SetIntensity(2800000.f);
	}
	else
	{
		ApplySectorBackdrop(TEXT("/Game/Textures/T_Sky_SiriusNebula.T_Sky_SiriusNebula"),
		                    FLinearColor(0.96f, 1.02f, 1.12f), 1.35f,
		                    FLinearColor(0.14f, 0.62f, 1.0f), FLinearColor(0.58f, 0.20f, 0.98f),
		                    FLinearColor(0.68f, 0.90f, 1.0f));
		ApplyPlanetAppearance(TEXT("/Game/Textures/T_SiriusPrime_Color.T_SiriusPrime_Color"),
		                      TEXT("/Game/Textures/T_SiriusPrime_Clouds.T_SiriusPrime_Clouds"),
		                      0.44f, 0.35f, 0.68f,
		                      FLinearColor(0.16f, 0.84f, 1.0f), FLinearColor(0.16f, 0.78f, 1.0f));
		PlanetMesh->SetWorldLocation(PlanetLocation);
		PlanetMesh->SetWorldScale3D(FVector(Scale));
		PlanetMesh->SetRelativeRotation(FRotator(62.f, 25.f, 0.f));
		MoonMesh->SetVisibility(true);
		MoonMesh->SetWorldLocation(PlanetLocation + FVector(32000.f, 20000.f, -6000.f));
		MoonMesh->SetWorldScale3D(FVector((PlanetRadiusCm * 0.24f) / 50.f));
		PlanetRimLight->SetWorldLocation(PlanetLocation + FVector(38000.f, -24000.f, 12000.f));
		PlanetRimLight->SetIntensity(2600000.f);
	}
}

void ASpaceEnvironment::SetJumpPoint(bool bVisible, const FVector& Location, FLinearColor Color)
{
	JumpPointDisc->SetVisibility(bVisible);
	JumpPointDisc->SetWorldLocation(FVector(Location.X, Location.Y, -25.f));
	JumpPointDisc->SetWorldScale3D(FVector(88.f, 88.f, 1.f));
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
			MID->SetScalarParameterValue(TEXT("Intensity"), 0.92f + 0.28f * FMath::Sin(PulseTime * 3.8f));
		}
	}
	PlanetMesh->AddLocalRotation(FRotator(0.f, DeltaTime * 0.45f, 0.f));
	if (CloudMesh->IsVisible())
	{
		CloudMesh->AddLocalRotation(FRotator(0.f, DeltaTime * 0.28f, 0.f));
	}
}

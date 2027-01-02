#include "SpaceEnvironment.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/AudioComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "GameMenu.h"
#include "EngineUtils.h"
#include "Engine/DirectionalLight.h"
#include "Components/DirectionalLightComponent.h"
#include "Engine/PostProcessVolume.h"
#include "Materials/MaterialParameterCollection.h"
#include "Kismet/KismetMaterialLibrary.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Sound/SoundBase.h"
#include "UObject/ConstructorHelpers.h"

namespace
{
    // Framing is in the tactical camera's tangent plane. The plate rotates with
    // the celestial sphere when a pilot changes heading, independent of zoom.
    struct FSectorSky
    {
        const TCHAR* Image;
        const TCHAR* Horizon;
        FLinearColor Centre;
        float Tilt;
        float Aspect;
        FLinearColor Tint;
        float Exposure;
    };

    const FSectorSky Skies[] = {
        {TEXT("Sky_SiriusNebula"), TEXT("NebulaWisp"), {.46f,.14f,.64f},  42, 1.73f, {.76f,.88f,1.32f}, .27f},
        {TEXT("Sky_SiriusNebula"), TEXT("Sky_SolDeep"), {.63f,.19f,.58f}, -28, 1.73f, {.53f,.78f,1.42f}, .33f},
        {TEXT("Sky_SolDeep"), TEXT("Sky_SiriusNebula"), {.73f,.45f,.68f}, 27, 1.21f, {.55f,1.06f,1.52f}, .68f},
        {TEXT("Sky_CrimsonRift"), TEXT("Sky_EmeraldVeil"), {.50f,.60f,.53f}, -44, 1.73f, {1.13f,.64f,.78f}, .29f},
        {TEXT("Sky_CrimsonRift"), TEXT("Sky_SaturnGold"), {.33f,.69f,.65f}, 36, 1.73f, {1.08f,.51f,.69f}, .41f},
        {TEXT("Sky_EmeraldVeil"), TEXT("Sky_CrimsonRift"), {.64f,.43f,.64f}, -32, .84f, {.34f,1.24f,1.18f}, .39f},
        {TEXT("NebulaWisp"), TEXT("Sky_SolDeep"), {.36f,.42f,.60f}, 148, 1.58f, {.80f,.99f,1.22f}, .38f},
        {TEXT("Sky_SaturnGold"), TEXT("Sky_EmeraldVeil"), {.75f,.63f,.59f}, 8, 1.07f, {.91f,.92f,1.31f}, .23f},
        {TEXT("Sky_CrimsonRift"), TEXT("Sky_SiriusNebula"), {.46f,.71f,.64f}, 152, 1.73f, {1.16f,.74f,.85f}, .34f},
        {TEXT("Sky_SolDeep"), TEXT("Sky_SaturnGold"), {.27f,.52f,.66f}, 16, 1.21f, {.70f,.94f,1.56f}, .46f},
        {TEXT("Sky_CrimsonRift"), TEXT("Sky_SaturnGold"), {.58f,.44f,.62f}, -18, 1.62f, {.86f,.50f,.74f}, .30f},
        {TEXT("Sky_EmeraldVeil"), TEXT("Sky_SolDeep"), {.42f,.56f,.65f}, 64, 1.18f, {.38f,1.12f,1.26f}, .42f},
        {TEXT("Sky_SolDeep"), TEXT("NebulaWisp"), {.52f,.36f,.60f}, -72, 1.30f, {.62f,.80f,1.18f}, .34f},
        {TEXT("Sky_SaturnGold"), TEXT("Sky_SiriusNebula"), {.38f,.48f,.62f}, 118, 1.34f, {1.16f,.92f,.66f}, .31f},
        {TEXT("Sky_SiriusNebula"), TEXT("Sky_CrimsonRift"), {.58f,.52f,.60f}, 96, 1.73f, {1.06f,.66f,1.30f}, .30f},
        {TEXT("Sky_EmeraldVeil"), TEXT("Sky_SaturnGold"), {.55f,.62f,.62f}, 148, 1.10f, {.50f,1.04f,1.10f}, .36f},
        {TEXT("Sky_SiriusNebula"), TEXT("NebulaWisp"), {.40f,.58f,.60f}, -112, 1.60f, {.70f,1.02f,1.28f}, .32f},
        {TEXT("Sky_CrimsonRift"), TEXT("Sky_SolDeep"), {.42f,.34f,.58f}, 74, 1.50f, {.98f,.62f,.56f}, .30f},
        {TEXT("Sky_SiriusNebula"), TEXT("Sky_EmeraldVeil"), {.55f,.24f,.62f}, 18, 1.73f, {.62f,1.05f,1.02f}, .30f},
        {TEXT("Sky_EmeraldVeil"), TEXT("Sky_SiriusNebula"), {.50f,.40f,.62f}, -148, 1.14f, {.62f,1.10f,.72f}, .34f},
        {TEXT("Sky_SiriusNebula"), TEXT("Sky_CrimsonRift"), {.36f,.66f,.60f}, -58, 1.73f, {.98f,.62f,1.42f}, .32f},
    };

    struct FWorldAppearance
    {
        const TCHAR* Surface;
        const TCHAR* Relief;
        FVector Centre;
        float Scale;
        FVector North;
        float Phase;
        FLinearColor Air;
        float HeightScale;
        float Clouds;
        float Ocean;
        float MoonScale;
        FVector MoonOffset;
    };

    UMaterialInstanceDynamic* SetMaterial(UStaticMeshComponent* Mesh, const TCHAR* Name)
    {
        const FString Path = FString::Printf(TEXT("/Game/Materials/M_%s.M_%s"), Name, Name);
        UMaterialInterface* Material = LoadObject<UMaterialInterface>(nullptr, *Path);
        if (!ensureMsgf(Material, TEXT("Missing orbital material %s"), *Path)) return nullptr;
        return Mesh->CreateDynamicMaterialInstance(0, Material);
    }

    void Texture(UMaterialInstanceDynamic* MID, FName Parameter, const FString& Name)
    {
        const FString Path = FString::Printf(TEXT("/Game/Textures/T_%s.T_%s"), *Name, *Name);
        UTexture2D* Map = LoadObject<UTexture2D>(nullptr, *Path);
        if (ensureMsgf(Map, TEXT("Missing orbital texture %s"), *Path))
        {
            MID->SetTextureParameterValue(Parameter, Map);
        }
    }

    FLinearColor Direction(const FVector& V)
    {
        const FVector N = V.GetSafeNormal();
        return FLinearColor(N.X, N.Y, N.Z);
    }
}

ASpaceEnvironment::ASpaceEnvironment()
{
    PrimaryActorTick.bCanEverTick = true;
    PrimaryActorTick.TickGroup = TG_PostUpdateWork;
    Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
    RootComponent = Root;
    CelestialFrame = CreateDefaultSubobject<USceneComponent>(TEXT("CelestialFrame"));
    CelestialFrame->SetupAttachment(Root);

    static ConstructorHelpers::FObjectFinder<UStaticMesh> Sphere(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Plane(TEXT("/Engine/BasicShapes/Plane.Plane"));
    auto Shape = [this](const TCHAR* Name, UStaticMesh* Mesh, USceneComponent* Parent, int32 Order)
    {
        UStaticMeshComponent* Component = CreateDefaultSubobject<UStaticMeshComponent>(Name);
        Component->SetupAttachment(Parent);
        Component->SetStaticMesh(Mesh);
        Component->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Component->SetGenerateOverlapEvents(false);
        Component->SetCastShadow(false);
        Component->SetTranslucentSortPriority(Order);
        return Component;
    };

    SkyDome = Shape(TEXT("SkyDome"), Sphere.Object, CelestialFrame, -120);
    SkyDome->SetRelativeScale3D(FVector(8800));
    FarDust = Shape(TEXT("FarDust"), Plane.Object, CelestialFrame, -115);
    FarDust->SetRelativeLocation(FVector(-202000, -48000, -70000));
    FarDust->SetRelativeRotation(FRotationMatrix::MakeFromZ(-FarDust->GetRelativeLocation()).Rotator());
    FarDust->SetRelativeScale3D(FVector(3500,3500,1));
    SunCoronaMesh = Shape(TEXT("SunCorona"), Plane.Object, CelestialFrame, -105);
    SunCoronaMesh->SetRelativeLocation(FVector(212000,-136000,-34000));
    SunCoronaMesh->SetRelativeRotation(FRotationMatrix::MakeFromZ(-SunCoronaMesh->GetRelativeLocation()).Rotator());
    SunCoronaMesh->SetRelativeScale3D(FVector(910,910,1));

    for (const TCHAR* Label : {TEXT("Starlight"), TEXT("BlueGiants"), TEXT("RedGiants")})
    {
        auto* Stars = CreateDefaultSubobject<UInstancedStaticMeshComponent>(Label);
        Stars->SetupAttachment(CelestialFrame);
        Stars->SetStaticMesh(Plane.Object);
        Stars->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Stars->SetGenerateOverlapEvents(false);
        Stars->SetCastShadow(false);
        Stars->SetTranslucentSortPriority(-110);
        StarLayers.Add(Stars);
    }

    Dust = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("OrbitalDust"));
    Dust->SetupAttachment(Root);
    Dust->SetStaticMesh(Plane.Object);
    Dust->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Dust->SetGenerateOverlapEvents(false);
    Dust->SetCastShadow(false);
    Dust->SetTranslucentSortPriority(-4);

    PlanetMesh = Shape(TEXT("SiriusPrime"), Sphere.Object, Root, -95);
    CloudMesh = Shape(TEXT("CloudLayer"), Sphere.Object, PlanetMesh, -92);
    CloudMesh->SetRelativeScale3D(FVector(1.0045));
    AtmosphereMesh = Shape(TEXT("AtmosphereHalo"), Sphere.Object, PlanetMesh, -91);
    AtmosphereMesh->SetRelativeScale3D(FVector(1.053));
    MoonMesh = Shape(TEXT("SiriusMoon"), Sphere.Object, Root, -99);
    SaturnRingsMesh = Shape(TEXT("SaturnRings"), Plane.Object, Root, -90);
    SaturnRingsMesh->SetVisibility(false);
    JumpPointDisc = Shape(TEXT("JumpPointDisc"), Plane.Object, Root, -5);
    JumpPointDisc->SetVisibility(false);
    for (const TCHAR* Name : {TEXT("BeaconAlpha"), TEXT("BeaconBeta"), TEXT("BeaconGamma")})
    {
        BeaconDiscs.Add(Shape(Name, Plane.Object, Root, -6));
        BeaconDiscs.Last()->SetVisibility(false);
    }
}

void ASpaceEnvironment::BuildStarfield()
{
    const FLinearColor Colours[] = {
        {.87f,.88f,1.0f}, {.32f,.62f,1.0f}, {1.0f,.59f,.29f}
    };
    FRandomStream Stream(37829);
    for (int32 Layer = 0; Layer < StarLayers.Num(); ++Layer)
    {
        auto* Stars = StarLayers[Layer].Get();
        if (UMaterialInstanceDynamic* Star = SetMaterial(Stars, TEXT("StarPoint")))
        {
            Star->SetVectorParameterValue(TEXT("StarColor"), Colours[Layer]);
        }
        // Depth-tested planes, all behind even the most distant mission planet.
        // A sparse long tail of large stars breaks up the pinprick field.
        const int32 Count = Layer == 0 ? 4900 : Layer == 1 ? 1600 : 800;
        TArray<FTransform> Instances;
        Instances.Reserve(Count);
        for (int32 Index = 0; Index < Count; ++Index)
        {
            const FVector Normal = Stream.VRand();
            const float Span = 7.f + 13.f*FMath::Square(Stream.FRand()) + (Index < 75 ? 23.f : 0.f);
            Instances.Emplace(FRotationMatrix::MakeFromZ(-Normal).ToQuat(), Normal*335000.0, FVector(Span,Span,1));
        }
        Stars->ClearInstances();
        Stars->AddInstances(Instances, false, false, false);
    }
}

void ASpaceEnvironment::BeginPlay()
{
    Super::BeginPlay();
    SkyMID = SetMaterial(SkyDome, TEXT("SpaceBackdrop"));
    PlanetMID = SetMaterial(PlanetMesh, TEXT("SiriusPrime"));
    CloudMID = SetMaterial(CloudMesh, TEXT("PlanetClouds"));
    RingsMID = SetMaterial(SaturnRingsMesh, TEXT("SaturnRings"));
    AtmosphereMID = SetMaterial(AtmosphereMesh, TEXT("PlanetAtmosphere"));
    JumpPointMID = SetMaterial(JumpPointDisc, TEXT("WarpPortal"));
    for (auto& Disc : BeaconDiscs) BeaconMIDs.Add(SetMaterial(Disc, TEXT("WarpPortal")));
    SunCoronaMID = SetMaterial(SunCoronaMesh, TEXT("StarCorona"));
    DustMID = SetMaterial(FarDust, TEXT("NebulaCloud"));
    SetMaterial(MoonMesh, TEXT("Moon"));
    BuildStarfield();
    if (FApp::CanEverRender())
    {
        GrainsMID = SetMaterial(Dust, TEXT("StarPoint"));
        for (int32 I=0; I<3; ++I)
        {
            auto* Wisp = NewObject<UStaticMeshComponent>(this);
            Wisp->SetupAttachment(Root);
            Wisp->SetStaticMesh(FarDust->GetStaticMesh());
            Wisp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            Wisp->SetCastShadow(false);
            Wisp->SetTranslucentSortPriority(-94);
            Wisp->SetWorldScale3D(FVector(1280,920,1));
            Wisp->SetWorldRotation(FRotator(0,37*I,0));
            Wisp->RegisterComponent();
            SetMaterial(Wisp, TEXT("NebulaCloud"));
            Wisps.Add(Wisp);
        }
        BuildDebris();
    }
    SetSectorVisuals(Sector);
    if (GetWorld()->AllowAudioPlayback())
    {
        if (USoundBase* Ambience = LoadObject<USoundBase>(nullptr, TEXT("/Game/Audio/SFX_AmbientSpace.SFX_AmbientSpace")))
        {
            const float Master = USpaceMenuSubsystem::GetMasterVolumeForWorld(GetWorld());
            AmbientAudio = UGameplayStatics::SpawnSound2D(GetWorld(), Ambience, 0.16f * Master, 1.f, 0.f, nullptr, false, true);
        }
    }
}

void ASpaceEnvironment::SetSectorVisuals(int32 MissionNumber)
{
    DebrisTime = 0.f;
    Sector = FMath::Clamp(MissionNumber, 1, UE_ARRAY_COUNT(Skies));
    // The director can select a mission before this actor begins play.
    if (!SkyMID || !PlanetMID || !CloudMID || !RingsMID || !AtmosphereMID) return;
    if (APlayerCameraManager* Eye = UGameplayStatics::GetPlayerCameraManager(this, 0))
    {
        Eye->SetGameCameraCutThisFrame();
    }
    const FSectorSky& Sky = Skies[Sector-1];
    struct FGrade { FLinearColor Key, Rim; FVector4 Gain; float Bloom; };
    // The sky carries the mood of a sector. Keep the key near white and the rim cool, or
    // grey Terran and scarlet Katuri hulls end up in the same colour.
    static const FGrade Grades[] = {
        {{1,.94f,.86f},{.26f,.62f,1},FVector4(.98,1,1.04,1),.68f},
        {{.90f,.95f,1},{.30f,.50f,1},FVector4(.97,.99,1.05,1),.72f},
        {{1,.90f,.79f},{.42f,.52f,1},FVector4(1.02,.99,.98,1),.72f},
        {{.90f,1,.96f},{.14f,.82f,.72f},FVector4(.95,1.03,1.01,1),.70f},
        {{1,.88f,.68f},{.62f,.58f,.92f},FVector4(1.03,1.01,.96,1),.75f},
        {{1,.96f,.90f},{.20f,.64f,1},FVector4(1,1,1.03,1),.74f},
        {{1,.89f,.80f},{.34f,.58f,1},FVector4(1.02,.99,.99,1),.76f},
        {{.86f,.96f,1},{.16f,.90f,.84f},FVector4(.95,1.02,1.06,1),.82f}
    };
    static constexpr int32 GradeIndex[] = {0,0,1,2,2,3,1,4,2,5,6,7,1,4,5,3,7,6,0,3,5};
    const auto& Grade = Grades[GradeIndex[Sector-1]];
    if (auto* MPC = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/Materials/MPC_SectorAtmosphere.MPC_SectorAtmosphere")))
        UKismetMaterialLibrary::SetVectorParameterValue(this,MPC,TEXT("RimTint"),Grade.Rim);
    for (TActorIterator<ADirectionalLight> It(GetWorld()); It; ++It)
    {
        auto* Light = It->FindComponentByClass<UDirectionalLightComponent>();
        if (!Light) continue;
        // The original cooked maps have no actor labels. Their authored headings are stable.
        const float Yaw = Light->GetComponentRotation().Yaw;
        if (It->ActorHasTag("Key") || FMath::Abs(Yaw-118.f)<1.f) Light->SetLightColor(Grade.Key,false);
        if (It->ActorHasTag("Rim") || FMath::Abs(Yaw+42.f)<1.f) Light->SetLightColor(Grade.Rim,false);
    }
    for (TActorIterator<APostProcessVolume> It(GetWorld()); It; ++It)
    {
        if (!It->bUnbound) continue;
        It->Settings.bOverride_ColorGain = true;
        It->Settings.ColorGain = Grade.Gain;
        It->Settings.bOverride_BloomIntensity = true;
        It->Settings.BloomIntensity = Grade.Bloom*.62f;
        It->Settings.bOverride_BloomThreshold = true;
        It->Settings.BloomThreshold = 1.5f;
        It->Settings.bOverride_Sharpen = true;
        It->Settings.Sharpen = .35f;
    }
    GrainColor = FLinearColor::LerpUsingHSV(FLinearColor(.32f,.56f,.78f),Sky.Tint,.45f);
    for (int32 I=0; I<Wisps.Num(); ++I)
        if (auto* MID = Cast<UMaterialInstanceDynamic>(Wisps[I]->GetMaterial(0)))
            MID->SetVectorParameterValue(TEXT("CloudColor"), Sky.Tint*(.08f+.03f*I));
    const FVector Sun = Sector == 11 ? FVector(125000,85000,-138000) : FVector(212000,-136000,-34000);
    SunCoronaMesh->SetRelativeLocation(Sun);
    SunCoronaMesh->SetRelativeRotation(FRotationMatrix::MakeFromZ(-Sun).Rotator());
    const float SunScale = Sector == 11 ? 1320.f : Sector == 12 ? 540.f : 910.f;
    SunCoronaMesh->SetRelativeScale3D(FVector(SunScale,SunScale,1));
    Texture(SkyMID, TEXT("SkyTex"), Sky.Image);
    Texture(SkyMID, TEXT("HorizonTex"), Sky.Horizon);
    const float Angle = FMath::DegreesToRadians(Sky.Tilt);
    SkyMID->SetVectorParameterValue(TEXT("SkyRotation"), FLinearColor(FMath::Cos(Angle), FMath::Sin(Angle), Sky.Aspect));
    SkyMID->SetVectorParameterValue(TEXT("SkyCentre"), Sky.Centre);
    SkyMID->SetVectorParameterValue(TEXT("SkyTint"), Sky.Tint);
    SkyMID->SetScalarParameterValue(TEXT("SkyBrightness"), Sky.Exposure*.84f);
    SkyMID->SetVectorParameterValue(TEXT("HorizonTint"), Sky.Tint * .29f);
    SkyMID->SetScalarParameterValue(TEXT("GalaxyPhase"), .16f + .137f * Sector);
    if (DustMID) DustMID->SetVectorParameterValue(TEXT("CloudColor"), Sky.Tint*.33f);
    if (SunCoronaMID) SunCoronaMID->SetVectorParameterValue(TEXT("SunColor"), Sky.Tint);

    FWorldAppearance Body = {
        TEXT("SiriusPrime"), TEXT("Mars"), PlanetLocation, 1.f, {-.85,.33,.41}, .36f,
        {.038f,.395f,1.05f}, .72f, .8f, .63f, .22f, {32000,20000,-6000}
    };
    if (Sector == 19) Body.Air = {.06f,.78f,.16f}; // The Syrrith have begun to plant.
    if (Sector == 3)
    {
        Body.Centre = FVector(-120000,-80000,-45000);
        Body.Scale = .72f;
        Body.MoonScale = 0.f;
    }
    else if (Sector == 4 || Sector == 5 || Sector == 9)
    {
        Body = {TEXT("Mars"), TEXT("Mars"), {22000,14000,-32000}, .98f, {-.84,-.36,.40}, .28f,
                {.50f,.14f,.055f}, 1.15f, 0, 0, .14f, {-28000,-20000,-5000}};
        if (Sector != 9)
        {
            Body.Centre = FVector(-105000,72000,-50000);
            Body.Scale = .62f;
            Body.MoonScale = 0.f;
        }
    }
    else if (Sector == 6)
    {
        Body = {TEXT("Tarymar"), TEXT("Moon"), {18000,-8000,-32000}, 1.04f, {-.86,-.38,.33}, .75f,
                {.039f,.65f,.58f}, .56f, .74f, .58f, .20f, {-30000,22000,-6000}};
    }
    else if (Sector == 7)
    {
        Body = {TEXT("Centauri"), nullptr, {26000,-4000,-34000}, 1.04f, {-.76,.49,.43}, .13f,
                {.045f,.32f,.81f}, 0, 0, 0, 0, {}};
    }
    else if (Sector == 8)
    {
        Body = {TEXT("Saturn"), nullptr, {4000,6000,-44000}, .88f, {-.977,.34,.11}, 0,
                {.52f,.30f,.11f}, 0, 0, 0, 0, {}};
    }
    else if (Sector == 10)
    {
        Body = {TEXT("Earth"), TEXT("Planet"), {24000,-12000,-32000}, 1.06f, {-.89,.26,.33}, .44f,
                {.038f,.27f,.92f}, 1.05f, .81f, .85f, .26f, {-32000,26000,-5000}};
    }
    else if (Sector == 11)
    {
        // Proxima Rift: crimson ringed gas world looming beyond the deep-space clash.
        Body = {TEXT("Mars"), TEXT("Mars"), {-78000, 54000, -48000}, .88f, {-.91,-.35,.22}, .22f,
                {.76f,.18f,.09f}, 1.15f, 0, 0, .20f, {32000,-24000,-6000}};
    }
    else if (Sector == 12)
    {
        // Apocalypse Outpost: dark eclipsed Outer Rim world with eerie emerald-cyan atmosphere.
        Body = {TEXT("Centauri"), nullptr, {86000, -52000, -46000}, .96f, {-.72,.52,.45}, .82f,
                {.06f,.85f,.92f}, 0, 0, 0, .24f, {-34000,28000,-6000}};
    }

    else if (Sector == 13)
    {
        // Kuiper Graveyard: a small frozen moon far from the sun.
        Body = {TEXT("Centauri"), TEXT("Moon"), {70000,-64000,-50000}, .58f, {-.60,.62,.50}, .70f,
                {.16f,.42f,.80f}, .40f, 0, 0, .16f, {-22000,26000,4000}};
    }
    else if (Sector == 14)
    {
        // Orion Gates: an amber giant behind the beacon network.
        Body = {TEXT("Saturn"), nullptr, {64000,58000,-62000}, 1.20f, {-.93,-.24,.28}, .12f,
                {.70f,.40f,.14f}, 0, 0, 0, .18f, {-46000,-30000,2000}};
    }
    else if (Sector == 15)
    {
        // Vega Shallows: a clouded ocean world under a violet sky.
        Body = {TEXT("SiriusPrime"), TEXT("Mars"), {30000,-70000,-52000}, .90f, {-.70,-.48,.53}, .55f,
                {.34f,.24f,.95f}, .72f, .9f, .63f, 0, {}};
    }
    else if (Sector == 16)
    {
        // Tarymar Deep: the station hangs over the night side.
        Body = {TEXT("Tarymar"), TEXT("Moon"), {-16000,20000,-36000}, 1.10f, {-.80,.42,.43}, .92f,
                {.039f,.55f,.62f}, .56f, .66f, .58f, .18f, {38000,-26000,-4000}};
    }
    else if (Sector == 17)
    {
        // Pale Gate: a bright ice world close under the gate.
        Body = {TEXT("Moon"), TEXT("Moon"), {34000,46000,-50000}, 1.02f, {-.66,-.58,.47}, .44f,
                {.30f,.62f,.95f}, .85f, 0, 0, .14f, {30000,-36000,3000}};
    }
    else if (Sector == 18)
    {
        // The Crown: a scorched ringed world, the last Terran shipyard.
        Body = {TEXT("Mars"), TEXT("Mars"), {58000,22000,-46000}, 1.16f, {-.88,.38,.28}, .34f,
                {.92f,.30f,.08f}, 1.15f, 0, 0, .22f, {-40000,34000,-3000}};
    }
    else if (Sector == 20)
    {
        // The Hollow: a burnt-out world with a green glow under its clouds.
        Body = {TEXT("Tarymar"), TEXT("Mars"), {42000,-52000,-54000}, 1.02f, {-.70,-.52,.49}, .74f,
                {.10f,.72f,.12f}, .95f, .6f, .1f, .16f, {-36000,30000,2000}};
    }
    else if (Sector == 21)
    {
        // The Still Point: a violet giant with rings, where all four fleets meet.
        Body = {TEXT("Saturn"), nullptr, {52000,10000,-60000}, 1.26f, {-.82,.44,.36}, .30f,
                {.46f,.18f,.92f}, 0, 0, 0, .18f, {-42000,-34000,3000}};
    }

    const float Scale = PlanetRadiusCm * Body.Scale / 50.f;
    const bool bHasRings = (Sector == 8 || Sector == 11 || Sector == 14 || Sector == 18 || Sector == 21);
    PlanetMesh->SetWorldLocation(Body.Centre);
    PlanetMesh->SetWorldScale3D(FVector(Scale));
    Texture(PlanetMID, TEXT("AlbedoTex"), FString(Body.Surface) + TEXT("_Color"));
    if (Body.Relief) Texture(PlanetMID, TEXT("TerrainTex"), FString(Body.Relief) + TEXT("_Normal"));
    PlanetMID->SetScalarParameterValue(TEXT("HeightScale"), Body.HeightScale);
    PlanetMID->SetScalarParameterValue(TEXT("NightStrength"), Sector == 10 ? 1.f : Sector <= 2 || Sector == 6 || Sector == 16 || Sector == 19 ? .85f : 0.f);
    PlanetMID->SetVectorParameterValue(TEXT("NightColor"), Sector == 10 ? FLinearColor(2.5f,1.31f,.46f) :
        Sector == 6 || Sector == 16 ? FLinearColor(.45f,2.15f,1.25f) : FLinearColor(.28f,1.85f,2.25f));
    PlanetMID->SetScalarParameterValue(TEXT("OceanGloss"), Body.Ocean);
    PlanetMID->SetScalarParameterValue(TEXT("RingStrength"), bHasRings ? 1.f : 0.f);
    CloudMesh->SetVisibility(Body.Clouds > 0);
    for (auto* Layer : {PlanetMID.Get(), CloudMID.Get()})
    {
        if (Body.Clouds > 0) Texture(Layer, TEXT("CloudTex"), FString(Body.Surface) + TEXT("_Clouds"));
        Layer->SetScalarParameterValue(TEXT("CloudOpacity"), Body.Clouds);
        Layer->SetScalarParameterValue(TEXT("DayPhase"), Body.Phase);
        Layer->SetVectorParameterValue(TEXT("PlanetNorth"), Direction(Body.North));
        Layer->SetVectorParameterValue(TEXT("AtmosphereColor"), Body.Air);
    }
    AtmosphereMID->SetVectorParameterValue(TEXT("AtmosphereColor"), Body.Air);

    SaturnRingsMesh->SetVisibility(bHasRings);
    if (bHasRings)
    {
        SaturnRingsMesh->SetWorldLocation(Body.Centre);
        SaturnRingsMesh->SetWorldRotation(FRotationMatrix::MakeFromZ(Body.North).Rotator());
        SaturnRingsMesh->SetWorldScale3D(FVector(Scale*2.35f,Scale*2.35f,1.f));
        RingsMID->SetScalarParameterValue(TEXT("BodyRadius"), Body.Scale*PlanetRadiusCm);
        RingsMID->SetVectorParameterValue(TEXT("PlanetNorth"), Direction(Body.North));
    }
    MoonMesh->SetVisibility(Body.MoonScale > 0);
    if (Body.MoonScale > 0)
    {
        MoonMesh->SetWorldLocation(Body.Centre+Body.MoonOffset);
        MoonMesh->SetWorldScale3D(FVector(PlanetRadiusCm*Body.MoonScale/50.f));
    }
    // The streaming heuristic cannot infer the custom spherical projection
    // from the mesh's UV density. Warm the active sector during its intro.
    for (auto* Mesh : {PlanetMesh.Get(), CloudMesh.Get(), MoonMesh.Get(), SaturnRingsMesh.Get()})
    {
        if (Mesh->IsVisible()) Mesh->PrestreamTextures(12.f, true);
    }
}

void ASpaceEnvironment::SetJumpPoint(bool bVisible, const FVector& Location, FLinearColor Color)
{
    JumpPointDisc->SetVisibility(bVisible);
    JumpPointDisc->SetWorldLocation(FVector(Location.X, Location.Y, -25.f));
    JumpPointDisc->SetWorldScale3D(FVector(88.f, 88.f, 1.f));
    if (JumpPointMID) JumpPointMID->SetVectorParameterValue(TEXT("PortalColor"), Color);
}

void ASpaceEnvironment::SetBeacon(int32 Index, bool bVisible, const FVector& Location, float Radius, FLinearColor Color)
{
    if (!BeaconDiscs.IsValidIndex(Index)) return;
    auto* Disc = BeaconDiscs[Index].Get();
    Disc->SetVisibility(bVisible);
    if (!bVisible) return;
    Disc->SetWorldLocation(FVector(Location.X, Location.Y, -1200.f));
    Disc->SetWorldScale3D(FVector(Radius/50.f, Radius/50.f, 1.f));
    if (BeaconMIDs.IsValidIndex(Index) && BeaconMIDs[Index])
    {
        BeaconMIDs[Index]->SetVectorParameterValue(TEXT("PortalColor"), Color);
        BeaconMIDs[Index]->SetScalarParameterValue(TEXT("Intensity"), .42f + .08f*FMath::Sin(GetWorld()->GetTimeSeconds()*2.2f + Index));
    }
}

void ASpaceEnvironment::Tick(float DeltaTime)
{
    Super::Tick(DeltaTime);
    if (AmbientAudio)
    {
        const float Master = USpaceMenuSubsystem::GetMasterVolumeForWorld(GetWorld());
        AmbientAudio->SetVolumeMultiplier(FMath::Max(0.0001f, 0.16f * Master));
    }
    if (const APlayerCameraManager* Eye = UGameplayStatics::GetPlayerCameraManager(this, 0))
    {
        CelestialFrame->SetWorldLocation(Eye->GetCameraLocation());
        if (Sector == 12)
        {
            const FVector View = PlanetMesh->GetComponentLocation()-Eye->GetCameraLocation();
            const FVector Lip = View + View.GetSafeNormal2D().RotateAngleAxis(90,FVector::UpVector)*PlanetRadiusCm*.91;
            SunCoronaMesh->SetRelativeLocation(Lip*1.6);
            SunCoronaMesh->SetRelativeRotation(FRotationMatrix::MakeFromZ(-Lip).Rotator());
        }
        if (!Belt.IsEmpty()) UpdateDebris(DeltaTime, *Eye);
    }
    if (JumpPointDisc->IsVisible() && JumpPointMID)
    {
        PulseTime += DeltaTime;
        const float Size = 88.f + 2.6f * FMath::Sin(PulseTime * 2.4f);
        JumpPointDisc->SetWorldScale3D(FVector(Size, Size, 1.f));
        JumpPointMID->SetScalarParameterValue(TEXT("Intensity"), 0.92f + 0.28f * FMath::Sin(PulseTime * 3.8f));
    }
}

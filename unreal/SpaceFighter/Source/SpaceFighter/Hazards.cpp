#include "Hazards.h"

#include "AIShip.h"
#include "BattleAudio.h"
#include "BattleVFX.h"
#include "CombatRegistry.h"
#include "Comms.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/DamageEvents.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "FighterPawn.h"
#include "FlightCombat.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "MissionMenu.h"
#include "SolidRocks.h"
#include "SpaceEffectActor.h"
#include "UObject/ConstructorHelpers.h"

namespace
{
    struct FMineField { int32 Mission; FVector Centre; int32 Count; float Spread; };
    const FMineField MineFields[] = {
        {4, {-26000, 4000, 0}, 6, 12000}, {4, {24000, 20000, 0}, 6, 12000}, {4, {22000, -24000, 0}, 6, 12000},
        {9, {-4000, -4000, 0}, 7, 14000}, {9, {16000, 30000, 0}, 6, 12000}, {9, {30000, -24000, 0}, 6, 12000},
        {13, {24000, -22000, 0}, 7, 13000}, {13, {22000, 28000, 0}, 7, 13000}, {13, {-16000, -20000, 0}, 5, 10000},
    };
    struct FStorm { int32 Mission; FVector Centre; float Radius; FVector Drift; };
    const FStorm Storms[] = {
        {5, {20000, 24000, 0}, 15000, {-120, -160, 0}},
        {11, {6000, -24000, 0}, 17000, {60, 190, 0}}, {11, {30000, 30000, 0}, 15000, {-90, -150, 0}},
        {14, {12000, 2000, 0}, 15000, {130, -110, 0}},
        {MissionMenu::Endless, {22000, 24000, 0}, 15000, {-120, -140, 0}},
    };
    const FLinearColor Alarm(1.f, .05f, .02f);
    const FLinearColor Ion(.30f, .55f, 1.f);

    UMaterialInterface* Finish(const TCHAR* Name)
    {
        return LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/Materials/Hull/MI_%s.MI_%s"), Name, Name));
    }
}

ASpaceMine::ASpaceMine()
{
    PrimaryActorTick.bCanEverTick = true;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Sphere(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Cone(TEXT("/Engine/BasicShapes/Cone.Cone"));
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Drum(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
    Body = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Body"));
    RootComponent = Body;
    Body->SetStaticMesh(Sphere.Object);
    Body->SetWorldScale3D(FVector(8.5));
    Body->SetCastShadow(false);
    Body->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
    FlightCombat::ConfigureHullCollision(Body, EShipFaction::Terran);

    auto Part = [this](const TCHAR* Name, UStaticMesh* Mesh, const FVector& Where, const FRotator& Turn, const FVector& Size)
    {
        auto* Piece = CreateDefaultSubobject<UStaticMeshComponent>(Name);
        Piece->SetupAttachment(Body);
        Piece->SetStaticMesh(Mesh);
        Piece->SetRelativeLocationAndRotation(Where, Turn);
        Piece->SetRelativeScale3D(Size);
        Piece->SetCastShadow(false);
        Piece->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    };
    Part(TEXT("Belt"), Drum.Object, FVector::ZeroVector, FRotator::ZeroRotator, FVector(1.14, 1.14, .16));
    // Contact horns on the poles, the belt and both hemispheres.
    int32 Index = 0;
    for (const float Pitch : {90.f, 38.f, 0.f, -38.f, -90.f})
        for (int32 I = 0; I < (FMath::Abs(Pitch) > 80.f ? 1 : 5); ++I)
        {
            const FVector Out = FRotator(Pitch, I*72.f + (Pitch == 0.f ? 36.f : 0.f), 0.f).Vector();
            Part(*FString::Printf(TEXT("Horn%d"), Index++), Cone.Object, Out*58., FRotationMatrix::MakeFromZ(Out).Rotator(), FVector(.17, .17, .34));
        }
    Spin = FRotator(FMath::FRandRange(-14.f, 14.f), FMath::FRandRange(-26.f, 26.f), 0.f);
    Blink = FMath::FRand();
}

float ASpaceMine::TakeDamage(float Amount, const FDamageEvent& Event, AController* By, AActor* Causer)
{
    if (Amount <= 0.f || IsActorBeingDestroyed()) return 0.f;
    Shooter = By;
    // A short delay lets a chain of mines run through the field.
    Fuse = Fuse > 0.f ? FMath::Min(Fuse, .12f) : .12f;
    return Amount;
}

void ASpaceMine::Tick(float Dt)
{
    Super::Tick(Dt);
    if (Body->GetNumMaterials() && !Body->OverrideMaterials.Num())
    {
        Body->SetMaterial(0, Finish(TEXT("Titanium")));
        for (USceneComponent* Child : Body->GetAttachChildren())
            if (auto* Piece = Cast<UStaticMeshComponent>(Child)) Piece->SetMaterial(0, Finish(Piece->GetFName() == TEXT("Belt") ? TEXT("Flame") : TEXT("Alloy")));
    }
    AddActorWorldRotation(Spin*Dt);
    const FVector Here = GetActorLocation();
    auto* Pilot = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0));
    const bool bFlying = Pilot && !Pilot->bDestroyed && !Pilot->IsInCutscene();
    if (bFlying && FVector::Dist2D(Here, Pilot->GetActorLocation()) < 15000.) UCommsSubsystem::Chatter(GetWorld(), {TEXT("Any_Mines")}, 600.f);
    if (Fuse <= 0.f && bFlying && FVector::Dist(Here, Pilot->GetActorLocation()) < TriggerRange)
    {
        Fuse = .85f;
        Blink = 1.f; // Beep at once.
    }
    const bool bLit = Fuse > 0.f;
    // The fuse beeps faster and higher until it blows.
    const float Near = 1.f - FMath::Clamp(Fuse/.85f, 0.f, 1.f);
    Blink += Dt*(bLit ? FMath::Lerp(5.f, 16.f, Near) : .8f);
    if (Blink >= 1.f && bLit) UBattleAudio::PlayLocal(GetWorld(), TEXT("MineBeep"), .30f, .04f, 1.f + .35f*Near);
    Blink = FMath::Frac(Blink);
    if (auto* FX = GetWorld()->GetSubsystem<UBattleVFX>(); FX && Blink < (bLit ? .5f : .22f))
        FX->BayFlare(Here + FVector(0, 0, 300), Alarm, bLit ? 2.2f : .7f);
    if (bLit && (Fuse -= Dt) <= 0.f) Explode();
}

void ASpaceMine::Explode()
{
    const FVector Here = GetActorLocation();
    UWorld* World = GetWorld();
    SetActorEnableCollision(false);
    Destroy();
    auto Force = [&Here](const FVector& Where) { return FMath::Clamp(1.2f - float(FVector::Dist(Here, Where))/BlastRange, 0.f, 1.f); };
    TArray<AAIShip*> Ships;
    if (auto* Reg = UCombatRegistrySubsystem::Get(World)) Reg->QueryShipsNear(Here, BlastRange + 4000.f, Ships);
    for (AAIShip* Ship : Ships)
    {
        if (!IsValid(Ship) || Ship->bDestroyed || Ship->bArriving || Ship->bCutsceneShip) continue;
        // Measure to the hull, not to the middle of a long ship.
        const FVector Near = Here + (Ship->GetActorLocation() - Here).GetSafeNormal()*FMath::Max(0., FVector::Dist(Here, Ship->GetActorLocation()) - Ship->GetShipLengthCm()*.4);
        const float Damage = (Ship->Faction == EShipFaction::Terran ? 240.f : 70.f)*Force(Near);
        if (Damage > 1.f) UGameplayStatics::ApplyDamage(Ship, Damage, Shooter.Get(), this, UDamageType::StaticClass());
    }
    if (auto* Pilot = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(World, 0)))
    {
        const float Strength = Force(Pilot->GetActorLocation());
        if (Strength > 0.f) UGameplayStatics::ApplyDamage(Pilot, 120.f*Strength, nullptr, this, UDamageType::StaticClass());
        else Pilot->AddCameraShake(60.f);
    }
    for (TActorIterator<ASpaceMine> It(World); It; ++It)
        if (*It != this && FVector::Dist(Here, It->GetActorLocation()) < BlastRange)
            It->TakeDamage(1.f, FDamageEvent(), Shooter.Get(), this);
    ASpaceEffectActor::SpawnExplosion(World, Here, 2.1f);
    UBattleAudio::Play(World, TEXT("MineBlast"), Here, .85f, .08f);
    ASpaceEffectActor::SpawnSecondary(World, Here, 1.4f);
}

AIonStorm::AIonStorm()
{
    PrimaryActorTick.bCanEverTick = true;
    RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Plane(TEXT("/Engine/BasicShapes/Plane.Plane"));
    for (int32 I = 0; I < 7; ++I)
    {
        auto* Cloud = CreateDefaultSubobject<UStaticMeshComponent>(*FString::Printf(TEXT("Cloud%d"), I));
        Cloud->SetupAttachment(RootComponent);
        Cloud->SetStaticMesh(Plane.Object);
        Cloud->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Cloud->SetCastShadow(false);
        Cloud->SetTranslucentSortPriority(-60 + I);
        Clouds.Add(Cloud);
    }
}

void AIonStorm::Init(float InRadius, const FVector& InDrift)
{
    Radius = InRadius;
    Drift = InDrift;
    auto* Gas = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materials/M_NebulaCloud.M_NebulaCloud"));
    for (int32 I = 0; I < Clouds.Num(); ++I)
    {
        // One wide sheet in the middle and smaller ones around it, below the fighting plane.
        const float Turn = I*360.f/(Clouds.Num()-1);
        const double Out = I ? Radius*.52 : 0.;
        Clouds[I]->SetRelativeLocation(FRotator(0, Turn, 0).RotateVector(FVector(Out, 0, 0)) - FVector(0, 0, 1800. + I*420.));
        Clouds[I]->SetRelativeRotation(FRotator(0, Turn*2.3f, 0));
        Clouds[I]->SetRelativeScale3D(FVector(I ? Radius*.0165f : Radius*.026f));
        if (Gas)
            Clouds[I]->CreateDynamicMaterialInstance(0, Gas)->SetVectorParameterValue(TEXT("CloudColor"),
                I % 2 ? FLinearColor(.15f, .30f, 1.05f) : FLinearColor(.30f, .18f, .95f));
    }
}

bool AIonStorm::Contains(const FVector& Point) const
{
    return FVector::DistSquared2D(Point, GetActorLocation()) < FMath::Square(Radius);
}

void AIonStorm::Tick(float Dt)
{
    Super::Tick(Dt);
    SetActorLocation(GetActorLocation() + Drift*Dt);
    for (int32 I = 0; I < Clouds.Num(); ++I) Clouds[I]->AddRelativeRotation(FRotator(0, (I % 2 ? 2.2f : -1.6f)*Dt, 0));

    TArray<AAIShip*> Ships;
    if (auto* Reg = UCombatRegistrySubsystem::Get(GetWorld())) Reg->QueryShipsNear(GetActorLocation(), Radius, Ships);
    TArray<FVector> Inside;
    for (AAIShip* Ship : Ships)
    {
        if (!IsValid(Ship) || Ship->bDestroyed || Ship->bArriving || Ship->bCutsceneShip || Ship->IsStationary() || !Contains(Ship->GetActorLocation())) continue;
        Ship->DrainShield(ShieldDrain*Dt);
        Inside.Add(Ship->GetActorLocation());
    }
    auto* Pilot = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0));
    const bool bPilot = Pilot && !Pilot->bDestroyed && !Pilot->IsInCutscene();
    const double Distance = Pilot ? FVector::Dist2D(Pilot->GetActorLocation(), GetActorLocation()) : 1e9;
    if (bPilot && Distance < Radius) Pilot->DrainShield(ShieldDrain*Dt);
    if (bPilot && Distance < Radius + 7000.) UCommsSubsystem::Chatter(GetWorld(), {TEXT("Any_Storm")}, 600.f);

    // Lightning inside the cloud, often reaching for a ship.
    if ((NextBolt -= Dt) > 0.f) return;
    NextBolt = FMath::FRandRange(.12f, .7f);
    const FVector From = GetActorLocation() + FVector(FMath::RandPointInCircle(Radius*.85f), FMath::FRandRange(-2600.f, 400.f));
    FVector To = From + FVector(FMath::RandPointInCircle(6500.f), FMath::FRandRange(-900.f, 900.f));
    if (bPilot && Distance < Radius && FMath::FRand() < .22f) To = Pilot->GetActorLocation() + FMath::VRand()*500.;
    else if (Inside.Num() && FMath::FRand() < .4f) To = Inside[FMath::RandRange(0, Inside.Num()-1)];
    if (FVector::Dist(From, To) > 11000.) return;
    if (auto* FX = GetWorld()->GetSubsystem<UBattleVFX>()) FX->Lightning(From, To, Ion);
    if (Distance < Radius + 4000.) UBattleAudio::PlayLocal(GetWorld(), TEXT("Thunder"), Distance < Radius ? .32f : .16f, .35f, FMath::FRandRange(.8f, 1.1f));
}

void Hazards::Spawn(UWorld& World, int32 Mission, const FVector& Pilot)
{
    Clear(World);
    SolidRocks::Spawn(World, Mission);
    FRandomStream Dice(Mission*1009 + 7);
    for (const FMineField& Field : MineFields)
    {
        if (Field.Mission != Mission) continue;
        for (int32 I = 0; I < Field.Count; ++I)
        {
            // Spread around a ring so that two mines rarely touch each other.
            const float Turn = (I + Dice.FRandRange(-.3f, .3f))*360.f/Field.Count;
            FVector Where = Field.Centre + FRotator(0, Turn, 0).RotateVector(FVector(Field.Spread*Dice.FRandRange(.35f, 1.f), 0, 0));
            Where.Z = Dice.FRandRange(-1400.f, 1400.f);
            Where = SolidRocks::FindClear(&World, Where, 1500.);
            if (FVector::Dist2D(Where, Pilot) < ASpaceMine::BlastRange*2.) continue;
            World.SpawnActor<ASpaceMine>(Where, FRotator(0, Turn, 0));
        }
    }
    for (const FStorm& Storm : Storms)
        if (Storm.Mission == Mission)
            if (auto* Cloud = World.SpawnActor<AIonStorm>(Storm.Centre, FRotator::ZeroRotator)) Cloud->Init(Storm.Radius, Storm.Drift);
}

void Hazards::Clear(UWorld& World)
{
    for (TActorIterator<ASpaceMine> It(&World); It; ++It) It->Destroy();
    for (TActorIterator<AIonStorm> It(&World); It; ++It) It->Destroy();
    SolidRocks::Clear(World);
}

bool Hazards::InStorm(const UWorld* World, const FVector& Point)
{
    for (TActorIterator<AIonStorm> It(World); It; ++It) if (It->Contains(Point)) return true;
    return false;
}

#include "SolidRocks.h"

#include "AIShip.h"
#include "BattleAudio.h"
#include "CombatRegistry.h"
#include "EngineUtils.h"
#include "FighterPawn.h"
#include "FighterProjectile.h"
#include "FlightCombat.h"
#include "Kismet/GameplayStatics.h"
#include "MissionMenu.h"
#include "ProceduralMeshComponent.h"
#include "SpaceEffectActor.h"
#include "SpacePowerup.h"

namespace
{
    // Large rocks and the number of medium ones drifting beside each. Keep them off spawn points,
    // gates, beacon rings, stations and convoy lanes. A ship that would warp in on one is moved aside.
    struct FRockSite { int32 Mission; FVector Centre; float Size; int32 Medium; };
    const FRockSite Sites[] = {
        {3, {-30000, 36000, 0}, 4200, 1}, {3, {-6000, 8000, 0}, 5400, 2}, {3, {-20000, -30000, 0}, 4200, 1},
        {3, {14000, -20000, 0}, 4600, 1}, {3, {24000, 24000, 0}, 4800, 1},
        {5, {22000, -16000, 0}, 4800, 1}, {5, {26000, 13000, 0}, 4200, 0}, {5, {-6000, 27000, 0}, 3800, 1}, {5, {-4000, -28000, 0}, 4200, 1},
        {8, {0, 10000, 0}, 5200, 1}, {8, {4000, -17000, 0}, 4600, 2}, {8, {-8000, 34000, 0}, 4200, 1},
        {8, {18000, -36000, 0}, 4200, 1}, {8, {20000, 28000, 0}, 4600, 1},
        {9, {-12000, 15000, 0}, 4600, 1}, {9, {-6000, -30000, 0}, 4800, 2}, {9, {19000, -13000, 0}, 4200, 0},
        {11, {-12000, 12000, 0}, 5400, 1}, {11, {-6000, -15000, 0}, 5000, 1}, {11, {20000, 4000, 0}, 4800, 1},
        {11, {10000, 36000, 0}, 4600, 1}, {11, {14000, -38000, 0}, 4400, 1}, {11, {-24000, -37000, 0}, 3800, 1},
        {13, {-10000, 2000, 0}, 5400, 2}, {13, {-14000, 31000, 0}, 4600, 1}, {13, {4000, 24000, 0}, 3900, 0},
        {13, {4000, -20000, 0}, 4200, 1}, {13, {54000, -16000, 0}, 4200, 1},
        {14, {-22000, 6000, 0}, 5200, 1}, {14, {4000, -14000, 0}, 5000, 1}, {14, {3000, 14000, 0}, 4400, 0},
        {14, {27000, 19000, 0}, 4400, 1}, {14, {28000, -27000, 0}, 4600, 1},
        {15, {-10000, -7000, 0}, 5400, 2}, {15, {-4000, 29000, 0}, 4800, 1}, {15, {30000, -19000, 0}, 4800, 1},
        {15, {6000, -32000, 0}, 4200, 1}, {15, {28000, 37000, 0}, 4200, 1},
        {18, {-26000, 24000, 0}, 4600, 1}, {18, {-26000, -24000, 0}, 4600, 1}, {18, {4000, 7500, 0}, 4400, 0}, {18, {3000, -18000, 0}, 4600, 0},
        {MissionMenu::Endless, {13000, -16000, 0}, 5000, 1}, {MissionMenu::Endless, {-8000, 27000, 0}, 4400, 1},
        {MissionMenu::Endless, {32000, 9000, 0}, 4600, 1}, {MissionMenu::Endless, {-36000, -28000, 0}, 4200, 1},
        {MissionMenu::Endless, {4000, -47000, 0}, 4600, 1}, {MissionMenu::Endless, {-44000, 24000, 0}, 4000, 1},
    };
    constexpr float MediumHealth = 260.f;
    constexpr float CrumbleTime = 2.4f;
    const FLinearColor Dust(.62f, .50f, .38f);

    const TArray<TWeakObjectPtr<ASolidRock>>& Rocks(const UWorld* World)
    {
        static const TArray<TWeakObjectPtr<ASolidRock>> None;
        const auto* Reg = UCombatRegistrySubsystem::Get(World);
        return Reg ? Reg->GetRocks() : None;
    }
}

ASolidRock::ASolidRock()
{
    PrimaryActorTick.bCanEverTick = true;
    RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

UProceduralMeshComponent* ASolidRock::Carve(const FRockShape& From, const FVector& Size, int32 Steps, bool bSolid)
{
    auto* Mesh = NewObject<UProceduralMeshComponent>(this);
    Mesh->SetupAttachment(RootComponent);
    Mesh->SetCastShadow(false);
    Mesh->SetGenerateOverlapEvents(false);
    Mesh->bUseComplexAsSimpleCollision = true;
    Mesh->SetCollisionEnabled(bSolid ? ECollisionEnabled::QueryOnly : ECollisionEnabled::NoCollision);
    Mesh->SetCollisionObjectType(FlightCombat::RockChannel());
    Mesh->SetCollisionResponseToAllChannels(ECR_Block);
    Mesh->SetVisibility(!bSolid);
    Mesh->SetMaterial(0, LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materials/M_Asteroid.M_Asteroid")));
    TArray<FVector> Vertices, Normals;
    TArray<int32> Indices;
    From.Append(Vertices, Normals, Indices, Steps, FVector::ZeroVector, Size);
    if (bSolid)
        for (const FVector& V : Vertices)
        {
            Reach = FMath::Max(Reach, V.Size2D());
            HalfHeight = FMath::Max(HalfHeight, FMath::Abs(V.Z));
        }
    Mesh->CreateMeshSection(0, Vertices, Indices, Normals, {}, TArray<FColor>(), {}, bSolid);
    Mesh->RegisterComponent();
    return Mesh;
}

void ASolidRock::Init(float Size, int32 Seed, bool bInBreakable)
{
    FRandomStream Random(Seed);
    bBreakable = bInBreakable;
    Health = MediumHealth;
    Shape.Emplace(Random, true);
    // Flat enough to leave the pilot a way over and under.
    Scale = FVector(1., Random.FRandRange(.78, .95), Random.FRandRange(.52, .64)) * Size;
    SpinRate = Random.FRandRange(1.5f, 4.f) * (bBreakable ? 2.5f : 1.f) * (Random.FRand() < .5f ? -1.f : 1.f);
    Body = Carve(*Shape, Scale, bBreakable ? 44 : 96, false);
    Carve(*Shape, Scale, bBreakable ? 12 : 20, true); // A coarse copy takes the hits.
    if (auto* Reg = UCombatRegistrySubsystem::Get(GetWorld())) Reg->RegisterRock(this);
}

void ASolidRock::EndPlay(const EEndPlayReason::Type Reason)
{
    if (auto* Reg = UCombatRegistrySubsystem::Get(GetWorld())) Reg->UnregisterRock(this);
    Super::EndPlay(Reason);
}

double ASolidRock::Depth(const FVector& Where, const FRotator& Facing, const FVector& HalfExtents, FVector& Out) const
{
    const FVector Local = GetActorTransform().InverseTransformPosition(Where);
    if (!Shape || Local.IsNearlyZero()) { Out = FVector::UpVector; return HalfHeight; }
    Out = GetActorQuat().RotateVector(Local/(Scale*Scale)).GetSafeNormal();
    const FVector Axis = Facing.UnrotateVector(Out).GetAbs();
    const double Hull = .8*(Axis*HalfExtents).Size();
    const double Centre = Local.Size();
    // Cheap test before the noise. No point of the rock is farther out than this.
    if (Centre > FMath::Max(Reach, HalfHeight) + Hull) return -1.;
    return (Shape->Surface(Local/Scale)*Scale).Size() + Hull - Centre;
}

void ASolidRock::Tick(float Dt)
{
    Super::Tick(Dt);
    if (Crumbling >= 0.f)
    {
        if ((Crumbling += Dt) >= CrumbleTime) { Destroy(); return; }
        const float Left = 1.f - FMath::SmoothStep(.35f, 1.f, Crumbling/CrumbleTime);
        for (const FShard& Shard : Shards)
        {
            Shard.Mesh->AddWorldOffset(Shard.Drift*Dt);
            Shard.Mesh->AddWorldRotation(Shard.Spin*Dt);
            Shard.Mesh->SetWorldScale3D(FVector(FMath::Max(.01f, Left)));
        }
        return;
    }
    AddActorWorldRotation(FRotator(0.f, SpinRate*Dt, 0.f));
    Touch();
}

// Push ships out of the rock. A hard knock also hurts.
void ASolidRock::Touch()
{
    const float Now = GetWorld()->GetTimeSeconds();
    auto Knock = [&](AActor* Who, const FVector& Out, double Speed, float Most)
    {
        float& Last = Bumped.FindOrAdd(Who, -10.f);
        if (Speed < 900. || Now - Last < .7f) return;
        Last = Now;
        const FVector Contact = Who->GetActorLocation() - Out*400.;
        ASpaceEffectActor::SpawnHitSpark(GetWorld(), Contact, Dust, 2.2f);
        UBattleAudio::Play(GetWorld(), TEXT("HullHit"), Contact, .4f, .2f);
        UGameplayStatics::ApplyDamage(Who, FMath::GetMappedRangeValueClamped(FVector2f(900.f, 12000.f), FVector2f(6.f, Most), float(Speed)), nullptr, this, nullptr);
    };
    FVector Out;
    auto* Pilot = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0));
    if (Pilot && !Pilot->bDestroyed && !Pilot->IsInCutscene())
        if (const double In = Depth(Pilot->GetActorLocation(), Pilot->GetActorRotation(), Pilot->GetHullHalfExtents(), Out); In > 0.)
            Knock(Pilot, Out, Pilot->BounceOff(Out, In), 48.f);

    TArray<AAIShip*> Ships;
    if (auto* Reg = UCombatRegistrySubsystem::Get(GetWorld())) Reg->QueryShipsNear(GetActorLocation(), Reach + 6000.f, Ships);
    for (AAIShip* Ship : Ships)
    {
        if (!IsValid(Ship) || Ship->bDestroyed || Ship->bArriving || Ship->bCutsceneShip || Ship->IsStationary()) continue;
        if (const double In = Depth(Ship->GetActorLocation(), Ship->GetActorRotation(), Ship->GetHullHalfExtents(), Out); In > 0.)
            Knock(Ship, Out, Ship->BounceOff(Out, In), 60.f);
    }
}

float ASolidRock::TakeDamage(float Amount, const FDamageEvent& Event, AController* By, AActor* Causer)
{
    if (Amount <= 0.f || Crumbling >= 0.f) return 0.f;
    const auto* Shot = Cast<AFighterProjectile>(Causer);
    const float Now = GetWorld()->GetTimeSeconds();
    if (Shot && Now >= NextChip)
    {
        NextChip = Now + .05f;
        ASpaceEffectActor::SpawnHitSpark(GetWorld(), Shot->GetStyle() == EShotStyle::TwinLaser ? Shot->GetBeamEnd() : Shot->GetActorLocation(), Dust, 1.3f);
        UBattleAudio::Play(GetWorld(), TEXT("HullHit"), Causer->GetActorLocation(), .10f, .12f);
    }
    if (!bBreakable) return 0.f;
    if ((Health -= Amount) <= 0.f) Break(Shot && Shot->IsPlayerOwned());
    return Amount;
}

void ASolidRock::Break(bool bPilot)
{
    Crumbling = 0.f;
    if (auto* Reg = UCombatRegistrySubsystem::Get(GetWorld())) Reg->UnregisterRock(this);
    SetActorEnableCollision(false);
    Body->SetVisibility(false);
    const FVector Here = GetActorLocation();
    for (int32 I = 0; I < 6; ++I)
    {
        FRandomStream Random(GetUniqueID()*31 + I);
        const FVector Way = (FMath::VRand()*FVector(1, 1, .6)).GetSafeNormal();
        auto* Mesh = Carve(FRockShape(Random), Scale*Random.FRandRange(.22, .42), 5, false);
        Mesh->SetWorldLocation(Here + Way*Reach*.45);
        Shards.Add({Mesh, Way*FMath::FRandRange(900., 2400.), FRotator(FMath::FRandRange(-70., 70.), FMath::FRandRange(-90., 90.), 0.)});
    }
    ASpaceEffectActor::SpawnSecondary(GetWorld(), Here, 2.f);
    ASpaceEffectActor::SpawnHitSpark(GetWorld(), Here, Dust, 4.f);
    if (!bPilot || FMath::FRand() > .5f) return;
    constexpr EPowerupType Finds[] = {EPowerupType::ShieldBoost, EPowerupType::ShieldBoost, EPowerupType::BeamWeapon, EPowerupType::BoltWeapon, EPowerupType::Rockets};
    ASpacePowerup::SpawnPowerup(GetWorld(), Here, Finds[FMath::RandRange(0, int32(UE_ARRAY_COUNT(Finds)) - 1)], FVector::ZeroVector);
}

void SolidRocks::Spawn(UWorld& World, int32 Mission)
{
    int32 Index = 0;
    for (const FRockSite& Site : Sites)
    {
        ++Index;
        if (Site.Mission != Mission) continue;
        FRandomStream Dice(Mission*733 + Index*37);
        auto Place = [&](FVector Where, float Size, bool bBreakable)
        {
            Where.Z = Dice.FRandRange(-700.f, 700.f);
            if (auto* Rock = World.SpawnActor<ASolidRock>(Where, FRotator(0.f, Dice.FRandRange(0.f, 360.f), 0.f)))
                Rock->Init(Size, Dice.RandRange(1, 1 << 24), bBreakable);
        };
        Place(Site.Centre, Site.Size, false);
        const float Turn = Dice.FRandRange(0.f, 360.f);
        for (int32 I = 0; I < Site.Medium; ++I)
        {
            const float Size = Dice.FRandRange(1500.f, 2100.f);
            Place(Site.Centre + FRotator(0.f, Turn + I*140.f, 0.f).RotateVector(FVector(Site.Size*1.15f + Size + Dice.FRandRange(2600.f, 4200.f), 0, 0)), Size, true);
        }
    }
}

void SolidRocks::Clear(UWorld& World)
{
    for (TActorIterator<ASolidRock> It(&World); It; ++It) It->Destroy();
}

bool SolidRocks::Blocks(const UWorld* World, const FVector& From, const FVector& To)
{
    for (const auto& Ref : Rocks(World))
    {
        if (!Ref.IsValid()) continue;
        // Squash the rock to a unit ball. The corners of the silhouette do not count.
        const FVector Size(.84*Ref->GetReach(), .84*Ref->GetReach(), .84*Ref->GetHalfHeight());
        const FVector A = (From - Ref->GetActorLocation())/Size, B = (To - Ref->GetActorLocation())/Size;
        if (FMath::PointDistToSegmentSquared(FVector::ZeroVector, A, B) < 1.) return true;
    }
    return false;
}

FVector SolidRocks::FindClear(const UWorld* World, FVector Where, double Room)
{
    for (int32 Pass = 0; Pass < 2; ++Pass)
        for (const auto& Ref : Rocks(World))
        {
            if (!Ref.IsValid()) continue;
            const FVector Away = (Where - Ref->GetActorLocation())*FVector(1, 1, 0);
            const double Short = Ref->GetReach() + Room - Away.Size();
            if (Short > 0.) Where += (Away.IsNearlyZero() ? FVector::ForwardVector : Away.GetSafeNormal())*Short;
        }
    return Where;
}

// Turn early enough to pass the rocks ahead, and stay on the side once chosen.
void AAIShip::AvoidRocks(FVector& Heading, float Speed, float Dt)
{
    AvoidTime -= Dt;
    const auto& Field = Rocks(GetWorld());
    if (Field.IsEmpty() || Speed < 300.f || bCutsceneShip) return;
    const FVector Here = GetActorLocation();
    const double Girth = RockGirth();
    double Look = FMath::Clamp(Girth + Speed*120.f/FMath::Max(20.f, TurnRate), 6000.f, 24000.f);
    // A rock behind the goal is not in the way.
    if (const AActor* Prey = CachedTarget.Get(); Prey && Behavior == EAIBehavior::Combat && !bWingRecalled)
        Look = FMath::Min(Look, FMath::Max(3000., FVector::Dist2D(Here, Prey->GetActorLocation()) - .6*HoldDistance(Prey)));
    auto Free = [&](const FVector& Way)
    {
        for (const auto& Ref : Field)
        {
            if (!Ref.IsValid() || ClearsRock(*Ref)) continue;
            const FVector To = (Ref->GetActorLocation() - Here)*FVector(1, 1, 0);
            const double Wide = Ref->GetReach() + Girth, Along = FVector::DotProduct(To, Way);
            if (Along <= 0.) continue;
            const double Miss = To.SizeSquared() - Along*Along;
            if (Miss < Wide*Wide && Along - FMath::Sqrt(Wide*Wide - Miss) < Look) return false;
        }
        return true;
    };
    if (Free(Heading)) return;
    for (const bool bKeepSide : {AvoidTime > 0.f, false})
        for (int32 Step = 1; Step <= (bKeepSide ? 11 : 17); ++Step)
            for (const float Side : {AvoidSide, -AvoidSide})
            {
                const FVector Way = Heading.RotateAngleAxis(Side*Step*10.f, FVector::UpVector);
                if ((bKeepSide && Side != AvoidSide) || !Free(Way)) continue;
                AvoidSide = Side;
                AvoidTime = 1.5f;
                Heading = Way;
                return;
            }
}

double AAIShip::RockGirth() const { return FMath::Max(HullHalfExtents.Y, HullHalfExtents.X*.7) + 500.; }

// Far enough above or below to pass.
bool AAIShip::ClearsRock(const ASolidRock& Rock) const
{
    return FMath::Abs(GetActorLocation().Z - Rock.GetActorLocation().Z) > Rock.GetHalfHeight() + HullHalfExtents.Z + 200.;
}

// The last word on the movement: let the closing speed run out before the surface and slide past.
void AAIShip::HoldOffRocks()
{
    if (bCutsceneShip) return;
    const FVector Here = GetActorLocation();
    for (const auto& Ref : Rocks(GetWorld()))
    {
        if (!Ref.IsValid()) continue;
        const FVector To = Ref->GetActorLocation() - Here;
        const double Room = To.Size2D() - Ref->GetReach() - RockGirth()*.8;
        if (Room > 9000.) continue;
        if (ClearsRock(*Ref))
        {
            // Overhead or below: do not sink onto it.
            if (Room < 0. && Velocity.Z*To.Z > 0.) Velocity.Z = 0.;
            continue;
        }
        const FVector Dir = To.IsNearlyZero() ? GetActorForwardVector() : To.GetSafeNormal2D();
        const double Closing = FVector::DotProduct(Velocity, Dir);
        const double Excess = Closing - FMath::Max(Room*1.6, -1800.);
        if (Excess <= 0.) continue;
        const FVector Side(-Dir.Y, Dir.X, 0);
        const double Drift = FVector::DotProduct(Velocity, Side);
        Velocity += Side*(FMath::Max(0., FMath::Min(Excess, Closing))*.5*(FMath::Abs(Drift) > 100. ? FMath::Sign(Drift) : AvoidSide)) - Dir*Excess;
    }
}

double AAIShip::BounceOff(const FVector& Out, double Depth)
{
    const FVector Flat = Out.GetSafeNormal2D(.01);
    const FVector Way = Flat.IsZero() ? GetActorForwardVector() : Flat;
    AddActorWorldOffset(Way*Depth);
    const double Closing = -FVector::DotProduct(Velocity, Way);
    if (Closing > 0.) Velocity += Way*Closing*1.3;
    return Closing;
}

double AFighterPawn::BounceOff(const FVector& Out, double Depth)
{
    FVector Way = Out;
    const double Limit = FlightCombat::GetPilotAltitude();
    // At the ceiling there is only the way sideways.
    if (FMath::Abs(GetActorLocation().Z + Out.Z*Depth) > Limit) Way = Out.GetSafeNormal2D(.01).IsZero() ? -GetActorForwardVector() : Out.GetSafeNormal2D();
    AddActorWorldOffset(Way*Depth);
    const double Closing = -FVector::DotProduct(Velocity + FVector(0, 0, VerticalVelocity), Way);
    if (Closing <= 0.) return 0.;
    Velocity += Way*Closing*1.35;
    Velocity.Z = 0.;
    if (VerticalVelocity*Way.Z < 0.) VerticalVelocity = 0.f;
    return Closing;
}

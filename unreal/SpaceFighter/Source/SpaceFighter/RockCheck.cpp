// The `flight` fixtures for solid rocks: cover, contact, and a way round for every kind of ship.
#include "MissionOneDirector.h"

#if WITH_EDITOR
#include "AIShip.h"
#include "EngineUtils.h"
#include "FighterPawn.h"
#include "FighterProjectile.h"
#include "FlightCombat.h"
#include "Kismet/GameplayStatics.h"
#include "SolidRocks.h"

namespace
{
    constexpr double CoverLane = 300000., ChaseLane = 360000., FirstLane = 420000., LaneStep = 60000.;
    const TCHAR* Travellers[] = {TEXT("dart"), TEXT("corsair"), TEXT("halberd"), TEXT("bastion"), TEXT("haven"), TEXT("atlas"), TEXT("wasp")};

    ASolidRock* PlaceRock(UWorld& World, const FVector& Where, float Size, bool bBreakable = false)
    {
        auto* Rock = World.SpawnActor<ASolidRock>(Where, FRotator::ZeroRotator);
        Rock->Init(Size, 4711, bBreakable);
        return Rock;
    }
}

// The part that needs no time to pass.
const TCHAR* AMissionOneDirector::CheckRockContact()
{
    auto* Pilot = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0));
    const FTransform Start = Pilot->GetActorTransform();
    const FVector Site(0, -500000, 0);
    ASolidRock* Rock = PlaceRock(*GetWorld(), Site, 4800.f);
    const TCHAR* Broken = nullptr;
    for (const float Height : {0.f, 4400.f, -4400.f})
    {
        Pilot->SetActorLocation(Site + FVector(-Rock->GetReach()*.7, 0, Height));
        Pilot->Velocity = FVector(8000, 0, 0);
        Pilot->CurrentShield = Pilot->MaxShield;
        Rock->Tick(.02f);
        const bool bHurt = Pilot->CurrentShield < Pilot->MaxShield;
        if (bHurt != (Height == 0.f)) Broken = TEXT("a rock ignored the height of the pilot");
        if (Height == 0.f && Pilot->Velocity.X > 0.) Broken = TEXT("a rock did not stop the pilot");
    }
    Pilot->SetActorTransform(Start);
    Pilot->Velocity = FVector::ZeroVector;
    Pilot->CurrentShield = Pilot->MaxShield;
    Rock->Destroy();

    ASolidRock* Medium = PlaceRock(*GetWorld(), Site, 1800.f, true);
    for (int32 I = 0; I < 20; ++I) UGameplayStatics::ApplyDamage(Medium, 26.f, nullptr, this, nullptr);
    if (SolidRocks::Blocks(GetWorld(), Site - FVector(9000, 0, 0), Site + FVector(9000, 0, 0))) Broken = TEXT("a medium rock survived its share of damage");
    Medium->Destroy();
    return Broken;
}

void AMissionOneDirector::BeginRockCheck()
{
    ClearAllShips();
    auto* Pilot = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0));
    Pilot->ResetFlightState(FTransform::Identity);
    auto Spawn = [this](const TCHAR* Key, EShipFaction Side, const FVector& Where, bool bAlive)
    {
        AAIShip* Ship = SpawnFleetShip(Key, Side, Where, FRotator(0, Side == EShipFaction::Katuri ? 0 : 180, 0), false);
        Ship->CurrentHull = Ship->MaxHull = 1e6f;
        Ship->CurrentShield = Ship->MaxShield = 0.f;
        Ship->SetActorTickEnabled(bAlive);
        return Ship;
    };
    // Hostile ships 0-2: a Twinboom and a target dummy's hunter, then Rook. Travellers follow.
    for (const double Lane : {CoverLane, ChaseLane, 0.}) PlaceRock(*GetWorld(), FVector(Lane ? 0 : 15000, Lane, 0), 4800.f);
    Spawn(TEXT("nautilus"), EShipFaction::Katuri, FVector(-14000, CoverLane, 0), false);
    Spawn(TEXT("nautilus"), EShipFaction::Katuri, FVector(-12000, ChaseLane, 0), false);
    Spawn(TEXT("twinboom"), EShipFaction::Terran, FVector(20000, CoverLane, 0), false);
    Spawn(TEXT("corsair"), EShipFaction::Terran, FVector(14000, ChaseLane, 0), true);
    Spawn(TEXT("corsair"), EShipFaction::Terran, FVector(36000, 0, 0), true)->MakeAce(1e6f, 0.f, false);
    for (int32 I = 0; I < UE_ARRAY_COUNT(Travellers); ++I)
    {
        const double Lane = FirstLane + LaneStep*I;
        PlaceRock(*GetWorld(), FVector(0, Lane, 0), 4800.f);
        AAIShip* Ship = Spawn(Travellers[I], EShipFaction::Terran, FVector(16000, Lane, 0), true);
        Ship->Behavior = Ship->bIsTransport ? EAIBehavior::TransportRun : EAIBehavior::Patrol;
        Ship->CarrierLaunchRemaining = 0;
        Ship->JumpPointLocation = FVector(-90000, Lane, 0);
        Ship->PatrolWaypoints = {Ship->JumpPointLocation};
    }
    ReviewStage = 9;
    ReviewFramesLeft = 0;
    ReviewTimeSum = 0.f;
}

// Returns true once everything has passed.
bool AMissionOneDirector::CheckRocks(FString& Broken)
{
    if (HostileShips.Num() != 3 + UE_ARRAY_COUNT(Travellers) || AlliedShips.Num() != 2) { Broken = TEXT("rock fixture lost ships"); return false; }
    auto* Pilot = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0));
    Pilot->CurrentHull = Pilot->MaxHull;
    static int32 Landed = 0, Beams = 0;
    static bool bOver = false, bFired = false;
    if (!ReviewFramesLeft++) { Landed = Beams = 0; bOver = bFired = false; }
    if (!bFired && ReviewTimeSum > 2.f) // Once everyone has warped in.
    {
        bFired = true;
        FlightCombat::FireTwinLaser(*HostileShips[0]->HullMesh, AlliedShips[0]->GetActorLocation(), 40.f, false);
        for (const double Height : {0., 4300.})
        {
            auto* Shot = GetWorld()->SpawnActor<AFighterProjectile>(FVector(12000, CoverLane, Height), FRotator(0, 180, 0));
            Shot->InitProjectile(nullptr, FVector(-20000, 0, 0), FLinearColor::Red, EShipFaction::Terran, 10.f);
            Shot->ConfigureRound(EFlightRound::Pulse, nullptr);
        }
    }
    for (TActorIterator<AFighterProjectile> It(GetWorld()); It; ++It)
    {
        if (It->GetStyle() == EShotStyle::TwinLaser && FMath::Abs(It->GetActorLocation().Y - CoverLane) < 5000.)
        {
            ++Beams;
            Landed += Cast<ASolidRock>(It->GetBeamVictim()) != nullptr;
        }
        bOver |= It->GetActorLocation().Z > 4000. && It->GetActorLocation().X < -6000. && FMath::Abs(It->GetActorLocation().Y - CoverLane) < 100.;
    }
    // Nobody may sink into a rock on the way.
    for (const auto& Ship : HostileShips)
        for (TActorIterator<ASolidRock> It(GetWorld()); It; ++It)
        {
            FVector Out;
            if (It->Depth(Ship->GetActorLocation(), Ship->GetActorRotation(), Ship->GetHullHalfExtents(), Out) > 0.)
                Broken = FString::Printf(TEXT("%s flew into a rock at %.1fs"), *Ship->ShipKey.ToString(), ReviewTimeSum);
        }
    if (!Broken.IsEmpty()) return false;
    if (ReviewTimeSum < 34.f) return false;
    if (AlliedShips[0]->CurrentHull < AlliedShips[0]->MaxHull) Broken = TEXT("a shot or beam went through a rock");
    else if (!bOver) Broken = TEXT("a rock stopped a shot above it");
    else if (!Beams || Landed < Beams - 4) Broken = FString::Printf(TEXT("a rock stopped only %d of %d beam samples"), Landed, Beams);
    else if (AlliedShips[1]->CurrentHull >= AlliedShips[1]->MaxHull) Broken = TEXT("a Corsair never found a line of fire round a rock");
    else if (HostileShips[2]->AceBurst < 1) Broken = TEXT("the ace never got round a rock to the pilot");
    for (int32 I = 0; I < UE_ARRAY_COUNT(Travellers) && Broken.IsEmpty(); ++I)
        if (HostileShips[I+3]->GetActorLocation().X > -7000.) Broken = FString::Printf(TEXT("%s was held up by a rock at %.0f"), Travellers[I], HostileShips[I+3]->GetActorLocation().X);
    if (!Broken.IsEmpty()) return false;
    UE_LOG(LogTemp, Display, TEXT("FlightCheck solid rocks passed, %d ships went round, cover held for %d beam samples"), int32(UE_ARRAY_COUNT(Travellers)), Landed);
    ClearAllShips();
    Pilot->ResetFlightState(FTransform::Identity);
    return true;
}
#endif

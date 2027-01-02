// Lieutenant Rook, a Terran ace who duels the pilot in five missions.
#include "AIShip.h"

#include "BattleAudio.h"
#include "BattleVFX.h"
#include "Comms.h"
#include "Components/StaticMeshComponent.h"
#include "FleetCheckpoint.h"
#include "MissionOneDirector.h"
#include "SpaceEffectActor.h"

namespace
{
    struct FAceVisit { int32 Mission; float Time, Hull, Shield; FVector Where; bool bFlees; };
    const FAceVisit Visits[] = {
        {5, 16.f, 420.f, 240.f, FVector(46000, 30000, 0), true},
        {8, 30.f, 520.f, 320.f, FVector(52000, -36000, 0), true},
        {11, 36.f, 640.f, 400.f, FVector(56000, 34000, 0), true},
        {14, 45.f, 760.f, 460.f, FVector(60000, -30000, 0), true},
        {18, 50.f, 1000.f, 600.f, FVector(60000, 40000, 0), false},
    };
    const FLinearColor Violet(.62f, .10f, 1.f);
}

void AAIShip::MakeAce(float Hull, float Shield, bool bFlees)
{
    bAce = true;
    bAceFlees = bFlees;
    Behavior = EAIBehavior::Combat;
    SetDurability(Hull, Shield);
    Spec.MaxSpeed *= 1.3f;
    Spec.TurnRateDeg *= 1.6f;
    Spec.WeaponRange = FMath::Max(Spec.WeaponRange, 26000.f);
    if (auto* FX = GetWorld()->GetSubsystem<UBattleVFX>())
        FX->AttachEngines(HullMesh, Violet, FMath::Clamp(ShipLengthCm / (1100.f * HullMesh->GetRelativeScale3D().X), .7f, 3.f));
}

// Weaving attack runs with short bursts, then a hard break to another height.
void AAIShip::SteerAce(AActor* Target, float Dt, FVector& Heading, float& Speed, float& Strafe)
{
    const FVector Here = GetActorLocation(), Goal = Target->GetActorLocation();
    const FVector To = (Goal - Here).GetSafeNormal2D();
    const float Dist = FVector::Dist2D(Here, Goal);
    const float Hold = HoldDistance(Target);
    AceClock += Dt;
    constexpr float Run = 4.2f, Break = 1.7f;
    if (AceClock > Run + Break)
    {
        AceClock = 0.f;
        OrbitDir = -OrbitDir;
        PeelZ = FMath::FRandRange(-2600.f, 2600.f);
    }
    if (AceClock > Run)
    {
        Heading = To.RotateAngleAxis(112.f * OrbitDir, FVector::UpVector);
        Speed = Spec.MaxSpeed * 1.25f;
        bSprint = true;
        TacticalHeight = PeelZ;
        return;
    }
    Heading = Dist < Spec.WeaponRange ? LeadPursuit(Target, .4f) : To;
    Speed = Dist > 24000.f ? Spec.MaxSpeed * 1.5f : Spec.MaxSpeed * FMath::Clamp((Dist - Hold - 1500.f) / 6000.f, .1f, 1.f);
    Strafe = Dist < 24000.f ? OrbitDir * Spec.MaxSpeed * (.55f + .3f * FMath::Sin(AceClock * 3.1f)) : 0.f;
    TacticalHeight = Goal.Z + 500.f * FMath::Sin(AceClock * 2.3f);
    if (Dist < Spec.WeaponRange && FireCooldown <= 0.f && FVector::DotProduct(To, GetActorForwardVector()) > .9f)
    {
        FireAt(Target);
        AttackTime += 1.f; // Shots in this burst.
        const bool bEnd = AttackTime >= (!bAce || AceBurst % 3 == 2 ? 2.f : 4.f);
        FireCooldown = !bEnd ? .12f : bAce ? 1.15f : NextFireDelay(.8f, 1.1f);
        if (bEnd) { AttackTime = 0.f; ++AceBurst; }
    }
}

AAIShip* AMissionOneDirector::SpawnAce(const FVector& Where, float Hull, float Shield, bool bFlees)
{
    const FVector Base = ObjectiveCentre();
    AAIShip* Rook = SpawnFleetShip(TEXT("corsair"), EShipFaction::Terran, Where, FRotator(0, (Base - Where).Rotation().Yaw, 0), false, false, TEXT("Lt. Rook"));
    if (Rook) Rook->MakeAce(Hull, Shield, bFlees);
    Ace = Rook;
    return Rook;
}

AAIShip* AMissionOneDirector::GetAce() const
{
    return Ace.IsValid() && !Ace->bDestroyed ? Ace.Get() : nullptr;
}

void AMissionOneDirector::UpdateAce()
{
    if (bAceCame) return;
    for (const FAceVisit& Visit : Visits)
    {
        if (Visit.Mission != CurrentMission || MissionElapsedSec < Visit.Time) continue;
        // Never turn up to an empty battlefield and hold up the victory.
        if (GetAliveHostilesCount() < (CurrentMission == 5 ? 2 : 4)) return;
        bAceCame = true;
        UE_LOG(LogTemp, Display, TEXT("Rook joined M%d at %.0fs"), CurrentMission, MissionElapsedSec);
        if (SpawnAce(ObjectiveCentre() + Visit.Where * FVector(.6, .6, 0), Visit.Hull, Visit.Shield, Visit.bFlees)) Story(TEXT("Ace"), .6f);
    }
}

void AMissionOneDirector::NotifyAceBeaten(AAIShip* Rook)
{
    UE_LOG(LogTemp, Display, TEXT("Rook fled M%d at %.0fs, pilot credited %d"), CurrentMission, MissionElapsedSec, Rook->WasCreditedToPlayer(GetWorld()->GetTimeSeconds()));
    if (Rook->WasCreditedToPlayer(GetWorld()->GetTimeSeconds()))
    {
        constexpr int32 Points = 1000;
        Score += Points;
        ++LoadRecord()->AceWins;
        AddFloat(Rook->GetActorLocation(), FString::Printf(TEXT("ROOK DRIVEN OFF  +%d"), Points), FLinearColor(.78f, .35f, 1.f));
    }
    ASpaceEffectActor::SpawnSecondary(GetWorld(), Rook->GetActorLocation(), 1.2f);
    UBattleAudio::Sting(GetWorld(), TEXT("StingCapital"));
    Story(TEXT("AceOut"), .2f);
}

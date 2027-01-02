// A turn halfway through some of the early missions. Each adds its own optional goal.
#include "MissionOneDirector.h"

#include "AIShip.h"
#include "BattleAudio.h"
#include "BattleVFX.h"
#include "FighterPawn.h"
#include "Kismet/GameplayStatics.h"
#include "SpaceEffectActor.h"

namespace
{
    constexpr EShipFaction Ours = EShipFaction::Katuri, Theirs = EShipFaction::Terran;
    constexpr float AresWarning = 2.8f, AresPause = 6.5f, AresRadius = 5200.f;
    const FLinearColor AresRed(1.f, .12f, .03f), AresHot(1.f, .78f, .45f);
}

void AMissionOneDirector::UpdateSecondAct(float Dt)
{
    if (CurrentMission == 3) UpdateCourier();
    else if (CurrentMission == 6) UpdateShuttles();
    else if (CurrentMission == 9) UpdateAres(Dt);
}

// Mission 3: the outpost's last courier carries our position to the nearest fleet.
void AMissionOneDirector::UpdateCourier()
{
    const AAIShip* Outpost = BossOutpost.Get();
    if (Act == 0)
    {
        if (!Outpost) return;
        BossOrigin = Outpost->GetActorLocation();
        if (!Outpost->bDestroyed) return;
        Act = 1;
        const FVector Out = (BossOrigin - BaseLocation).GetSafeNormal2D();
        AAIShip* Courier = SpawnFleetShip(TEXT("petrel"), Theirs, BossOrigin + Out*6000., Out.Rotation(), false, false, TEXT("Terran Courier"));
        if (!Courier) return;
        Courier->Behavior = EAIBehavior::TransportRun;
        Courier->JumpPointLocation = BossOrigin + Out*62000.;
        Courier->Spec.MaxSpeed = 5200.f;
        Courier->SetDurability(90.f, 70.f);
        Marks.Init(Courier, 1);
        FMissionGoal& Goal = AddGoal("courier", TEXT("Stop the courier"), true);
        Goal.Ship = Courier;
        Goal.bMark = true;
        Announce(TEXT("A COURIER IS RUNNING"), TEXT("It knows where our fleet hides. Catch it before it jumps."));
        Story(TEXT("Courier"), .1f);
        return;
    }
    if (Act != 1) return;
    if (TransportsEscaped)
    {
        Act = 2;
        ResolveGoal("courier", false);
        WarpGroup(Theirs, {TEXT("corsair"), TEXT("halberd"), TEXT("corsair"), TEXT("hornet"), TEXT("hornet")}, BossOrigin + (BossOrigin - BaseLocation).GetSafeNormal2D()*26000., BaseLocation);
        Announce(TEXT("THE COURIER GOT AWAY"), TEXT("A patrol answered its call. Finish it and leave."), TEXT("Destroy the answering patrol"));
        Story(TEXT("Away"));
    }
    else if (!Marks[0].IsValid() || Marks[0]->bDestroyed)
    {
        Act = 2;
        ResolveGoal("courier", true);
        Story(TEXT("Silent"));
    }
}

// Mission 6: the citadels send their children away under fire.
void AMissionOneDirector::UpdateShuttles()
{
    constexpr int32 Shuttles = 4;
    if (Act == 0)
    {
        const AAIShip* Citadel = GetBossOutpost();
        if (Phase != EMissionPhase::CombatWave3 || !Citadel) return;
        Act = 1;
        const FVector From = Citadel->GetActorLocation(), Out = (From - ObjectiveCentre()).GetSafeNormal2D();
        for (int32 I = 0; I < Shuttles; ++I)
        {
            const FVector Side = FVector(-Out.Y, Out.X, 0.)*((I - 1.5)*3600.);
            AAIShip* Shuttle = SpawnFleetShip(TEXT("nymph"), Ours, From + Out*9000. + Side, Out.Rotation(), false, true, TEXT("Evacuation Shuttle"));
            if (!Shuttle) continue;
            Shuttle->Behavior = EAIBehavior::TransportRun;
            Shuttle->JumpPointLocation = From + Out*64000. + Side;
            Shuttle->bIsCarrierCraft = true; // They never join the fleet.
            Shuttle->SetDurability(120.f, 90.f);
            Marks.Add(Shuttle);
        }
        InitialAllies += Marks.Num();
        FMissionGoal& Goal = AddGoal("shuttles", TEXT("Cover the evacuation shuttles"), true, Shuttles - 1);
        if (Marks.Num()) { Goal.Ship = Marks[1 % Marks.Num()]; Goal.bMark = true; }
        After(3.f, [this]
        {
            if (GetAliveHostilesCount() < 24 && Marks.Num() && Marks[0].IsValid())
                WarpGroup(Theirs, {TEXT("hornet"), TEXT("corsair"), TEXT("hornet")}, Marks[0]->GetActorLocation() + FVector(15000, 26000, 0), Marks[0]->GetActorLocation());
        });
        Announce(TEXT("SHUTTLES LAUNCHED"), TEXT("The citadel is sending its children to safety. Keep the raiders off them."));
        Story(TEXT("Shuttles"), .1f);
        return;
    }
    FMissionGoal* Goal = FindGoal("shuttles");
    if (!Goal || Goal->State != EGoalState::Active) return;
    Goal->Count = SuppliesDelivered;
    if (SuppliesDelivered >= Shuttles - 1)
    {
        ResolveGoal("shuttles", true);
        EscapedAllies += Shuttles - SuppliesLost; // Safe, so they count as survivors.
        Story(TEXT("Safe"));
    }
    else if (SuppliesLost > 1) ResolveGoal("shuttles", false);
    else
        for (const auto& Ref : Marks)
            if (Ref.IsValid() && !Ref->bDestroyed) { Goal->Ship = Ref; break; }
}

// Mission 9: the Ares guns on the surface of Mars fire where the outposts tell them to.
// The circle marks the next shot. It spares nobody, so Terrans can be lured into it.
void AMissionOneDirector::UpdateAres(float Dt)
{
    auto* Pilot = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0));
    auto* FX = GetWorld()->GetSubsystem<UBattleVFX>();
    if (!Pilot) return;
    const bool bSpotters = ObjectiveStations.ContainsByPredicate([](const auto& Ref){ return Ref.IsValid() && !Ref->bDestroyed; });
    if (!bSpotters || Pilot->bDestroyed)
    {
        ResolveGoal("ares", !bBossHit);
        ActTime = 0.f;
        return;
    }
    if (Act == 0)
    {
        if (MissionElapsedSec < 14.f) return;
        Act = 1;
        ActTime = 0.f;
        bBossHit = false;
        AddGoal("ares", TEXT("Never get caught by the Ares guns"), true);
        Announce(TEXT("ARES GUNS ONLINE"), TEXT("Surface batteries are firing into orbit. Get out of every red circle."));
        Story(TEXT("Ares"), .1f);
        return;
    }
    const float Was = ActTime;
    ActTime += Dt;
    if (ActTime < AresPause) return;
    if (Was < AresPause)
    {
        BossOrigin = (Pilot->GetActorLocation() + Pilot->GetVelocityVector()*1.1f)*FVector(1, 1, 0);
        UBattleAudio::PlayLocal(GetWorld(), TEXT("TwinLaserCharge"), .3f, 0.f, .5f);
    }
    const float Ready = (ActTime - AresPause)/AresWarning;
    const FVector Muzzle = BossOrigin + FVector(-9000, 7000, -60000);
    if (Ready < 1.f)
    {
        if (!FX) return;
        FX->Ring(BossOrigin, AresRadius, AresRed, 90.f + 60.f*FMath::Sin(Ready*40.f));
        FX->Ring(BossOrigin, AresRadius*(1.f - Ready), AresRed, 120.f);
        FX->AimLine(Muzzle, BossOrigin, AresRed);
        return;
    }
    if (Was < AresPause + AresWarning)
    {
        ASpaceEffectActor::SpawnExplosion(GetWorld(), BossOrigin, 4.6f);
        UBattleAudio::Play(GetWorld(), TEXT("CapitalBlast"), BossOrigin, .9f);
        for (const auto* Side : {&AlliedShips, &HostileShips})
        {
            const auto Line = *Side; // A wreck may change the list.
            for (const auto& Ref : Line)
                if (Ref.IsValid() && !Ref->bDestroyed && !Ref->IsStationary() && FVector::Dist2D(Ref->GetActorLocation(), BossOrigin) < AresRadius)
                    UGameplayStatics::ApplyDamage(Ref.Get(), 150.f, nullptr, nullptr, UDamageType::StaticClass());
        }
        if (FVector::Dist2D(Pilot->GetActorLocation(), BossOrigin) < AresRadius)
        {
            bBossHit = true;
            UGameplayStatics::ApplyDamage(Pilot, 80.f, nullptr, nullptr, UDamageType::StaticClass());
            ResolveGoal("ares", false);
        }
        else AddFloat(Pilot->GetActorLocation(), TEXT("EVADED"), FLinearColor(.055f, 1.f, .56f));
    }
    const float After = ActTime - AresPause - AresWarning;
    if (FX && After < .7f)
    {
        // A bundle of hot lines through the circle, thinning out as it fades.
        const float Spread = 620.f*(1.f - After/.7f);
        for (int32 I = 0; I < 11; ++I)
        {
            const FVector Off = FVector(FMath::Cos(I*2.4f), FMath::Sin(I*2.4f), 0.)*Spread*FMath::Sqrt(I/11.f);
            FX->AimLine(Muzzle + Off, BossOrigin + Off + FVector(1200, -900, 9000), I < 5 ? AresHot : AresRed);
        }
        FX->Ring(BossOrigin, AresRadius*FMath::Min(1.f, After*3.f), AresHot, 260.f*(1.f - After/.7f));
    }
    if (After > .7f) ActTime = 0.f;
}

bool AMissionOneDirector::IsAresAiming() const
{
    const AActor* Pilot = UGameplayStatics::GetPlayerPawn(GetWorld(), 0);
    return CurrentMission == 9 && Act == 1 && ActTime >= AresPause && ActTime < AresPause + AresWarning &&
        Pilot && FVector::Dist2D(Pilot->GetActorLocation(), BossOrigin) < AresRadius;
}

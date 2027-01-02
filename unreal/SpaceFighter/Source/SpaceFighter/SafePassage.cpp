// Mission 17: Captain Voss leaves the war. Hand her scattered ships our recognition codes,
// then bring her carrier to the gate that Kane's loyalists are blocking.
#include "MissionOneDirector.h"

#include "AIShip.h"
#include "FighterPawn.h"
#include "Kismet/GameplayStatics.h"
#include "SpaceEffectActor.h"

namespace
{
    constexpr EShipFaction Ours = EShipFaction::Katuri;
    constexpr EShipFaction Theirs = EShipFaction::Terran;
    constexpr double LinkRange = 15000.;
    constexpr float LinkSeconds = 3.f;
    constexpr double BlockedRange = 27000.; // The Meridian waits this far from a jammed gate.
    constexpr float Cruise = 2500.f;
    const FVector Start(-16000, 0, 0);
    const FVector Gate(56000, 0, 0);
    const FVector Lost[] = {{-4000, -40000, 0}, {26000, -14000, 0}, {2000, 38000, 0}};
}

void AMissionOneDirector::SetupSafePassage()
{
    StationGroupLabel = TEXT("DEFECTING SHIPS");
    JumpPointLocation = Gate;
    WarpGroup(Ours, {TEXT("sickle"), TEXT("nautilus"), TEXT("manta"), TEXT("sickle"), TEXT("talon"), TEXT("scarab"), TEXT("scarab")}, BaseLocation + FVector(9000, 0, 0), Gate);
    SpawnStranded(TEXT("corsair"), TEXT("TFS Ardent"), Lost[0]);
    SpawnStranded(TEXT("halberd"), TEXT("TFS Halcyon"), Lost[1]);
    SpawnStranded(TEXT("lancer"), TEXT("TFS Lark"), Lost[2]);
    for (FMissionGoal& Goal : Goals) Goal.Text.ReplaceInline(TEXT("Rescue"), TEXT("Link up with"));
    for (const auto& Ship : Marks)
        if (Ship.IsValid()) Ship->SetDurability(FMath::Max(Ship->MaxHull, 420.f), 260.f);
    Meridian = SpawnFleetShip(TEXT("haven"), Ours, Start, FRotator::ZeroRotator, false, true, TEXT("TFS Meridian"));
    if (Meridian.IsValid())
    {
        Meridian->Behavior = EAIBehavior::StationaryOutpost;
        Meridian->SetDurability(1900.f, 1100.f);
        Meridian->IncomingDamageMultiplier = .6f;
    }
    AddGoal("crews", TEXT("Bring every crew home"), true);
    WarpGroup(Theirs, {TEXT("corsair"), TEXT("hornet"), TEXT("kestrel"), TEXT("kestrel")}, Lost[0] + FVector(12000, -20000, 0), Lost[0]);
    WarpGroup(Theirs, {TEXT("halberd"), TEXT("hornet"), TEXT("dart"), TEXT("dart")}, Lost[1] + FVector(24000, 0, 0), Lost[1]);
    WarpGroup(Theirs, {TEXT("anvil"), TEXT("corsair"), TEXT("dart"), TEXT("dart")}, Lost[2] + FVector(12000, 20000, 0), Lost[2]);
    RaidTimer = 24.f;
    Announce(TEXT("SAFE PASSAGE"), TEXT("Fly close to each defecting ship to hand over our recognition codes."),
             TEXT("Link up with Captain Voss's scattered ships"));
}

// Where the pilot has to be next, or nothing when only fighting is left.
bool AMissionOneDirector::GetLinkPoint(const FVector& From, FVector& Out) const
{
    if (CurrentMission != SafePassage || Act > 0) return false;
    double Best = TNumericLimits<double>::Max();
    for (const FMissionGoal& Goal : Goals)
    {
        if (!Goal.bMark || Goal.State != EGoalState::Active || !Goal.Ship.IsValid()) continue;
        const double Range = FVector::Dist2D(From, Goal.Ship->GetActorLocation());
        if (Range < Best) { Best = Range; Out = Goal.Ship->GetActorLocation(); }
    }
    return Best < TNumericLimits<double>::Max();
}

void AMissionOneDirector::UpdateSafePassage(float Dt)
{
    const bool bThrough = SuppliesDelivered > 0;
    if (!bThrough && (!Meridian.IsValid() || Meridian->bDestroyed))
        return EnterEndPhase(EMissionPhase::Defeat, TEXT("THE MERIDIAN WAS LOST"), TEXT("Nobody else will dare to change sides. Press R to Retry."));

    const AActor* Pilot = UGameplayStatics::GetPlayerPawn(GetWorld(), 0);
    if (Act == 0)
    {
        int32 Waiting = 0;
        for (const auto& Ref : Marks)
        {
            AAIShip* Ship = Ref.Get();
            FMissionGoal* Goal = Goals.FindByPredicate([&Ref](const FMissionGoal& G){ return G.bMark && G.Ship == Ref; });
            if (!Goal || Goal->State != EGoalState::Active) continue;
            if (!Ship || Ship->bDestroyed) { ResolveGoal(Goal->Id, false); continue; }
            ++Waiting;
            const bool bNear = Pilot && FVector::Dist2D(Pilot->GetActorLocation(), Ship->GetActorLocation()) < LinkRange;
            Goal->Progress = FMath::Clamp(FMath::Max(0.f, Goal->Progress) + Dt/LinkSeconds*(bNear ? 1.f : -.5f), 0.f, 1.f);
            if (Goal->Progress < 1.f) continue;
            --Waiting;
            Ship->Behavior = EAIBehavior::Combat;
            Ship->IncomingDamageMultiplier = .7f;
            Ship->CurrentShield = Ship->MaxShield;
            ObjectiveStations.Remove(Ref);
            ASpaceEffectActor::SpawnShieldRipple(GetWorld(), Ship->GetActorLocation(), FShipCatalog::FactionAccent(Ours), 5.f);
            Announce(Ship->DisplayName.ToUpper() + TEXT("  —  CODES ACCEPTED"), TEXT("Our fleet will no longer fire on them. They are turning to help."));
            if (!bFlagD) Story(TEXT("Link"));
            bFlagD = true;
            ResolveGoal(Goal->Id, true);
            // Each answer gives the pilot away, and a hunting pair comes for the Vengeance.
            const FVector Here = Ship->GetActorLocation();
            WarpGroup(Theirs, {TEXT("twinboom"), TEXT("corsair"), TEXT("hornet")}, Here + (Gate - Here).GetSafeNormal2D()*34000., Here);
        }
        if (Waiting && (RaidTimer -= Dt) <= 0.f && RaidCount < 3)
        {
            ++RaidCount;
            RaidTimer = 24.f;
            WarpGroup(Theirs, {TEXT("hornet"), TEXT("corsair"), TEXT("hornet")}, Start + FVector(26000, RaidCount % 2 ? 46000 : -46000, 0), Start);
            Announce(TEXT("LOYALISTS INBOUND"), TEXT("They have found the Meridian. Link up with the others before more arrive."));
        }
        if (Waiting) return;
        Act = 1;
        ActTime = 0.f;
        Phase = EMissionPhase::CombatWave2;
        ObjectiveStations.Init(Meridian, 1);
        StationGroupLabel = TEXT("TFS MERIDIAN");
        Meridian->Behavior = EAIBehavior::TransportRun;
        Meridian->JumpPointLocation = Gate;
        Meridian->Spec.MaxSpeed = Cruise;
        FMissionGoal& Goal = AddGoal("meridian", TEXT("Bring the Meridian to the gate"), false);
        Goal.Ship = Meridian;
        Goal.bMark = true;
        WarpGroup(Theirs, {TEXT("bulwark"), TEXT("corsair"), TEXT("corsair"), TEXT("bulwark")}, FVector(20000, 52000, 0), Start);
        Announce(TEXT("THE MERIDIAN IS UNDER WAY"), TEXT("Four thousand people are aboard. Stay with her."), TEXT("Escort the TFS Meridian to the gate"));
        Story(TEXT("Traitors"), 1.5f);
        After(16.f, [this]
        {
            WarpGroup(Theirs, {TEXT("twinboom"), TEXT("halberd"), TEXT("twinboom"), TEXT("hornet"), TEXT("hornet")}, FVector(38000, -48000, 0), Meridian.IsValid() ? Meridian->GetActorLocation() : Start);
            Announce(TEXT("TWINBOOMS  —  WEST"), TEXT("They are going for the Meridian. Get between them."));
        });
        After(24.f, [this]{ Story(TEXT("Rook"), 0.f); });
        After(28.f, [this]
        {
            // The jammer ship holds the gate shut.
            const auto Line = WarpGroup(Theirs, {TEXT("lancer"), TEXT("bastion"), TEXT("lancer"), TEXT("anvil"), TEXT("corsair"), TEXT("corsair"), TEXT("anvil")}, Gate + FVector(-4000, 0, 0), Start);
            if (Line.Num() > 1)
            {
                AAIShip* Jammer = Line[1];
                Jammer->DisplayName = TEXT("TFS Retribution");
                Jammer->SetDurability(1250.f, 700.f);
                Jammer->bIsBossOutpost = true;
                BossOutpost = Jammer;
                FMissionGoal& Block = AddGoal("jammer", TEXT("Destroy the TFS Retribution"), false);
                Block.Ship = Jammer;
                Block.bMark = true;
            }
            Act = 2;
            Phase = EMissionPhase::CombatWave3;
            CallReserve(5, FVector(6000, 46000, 0), Gate);
            WarpGroup(Ours, {TEXT("sickle"), TEXT("talon"), TEXT("sickle"), TEXT("talon")}, FVector(12000, 44000, 0), Gate);
            Announce(TEXT("THE GATE IS JAMMED"), TEXT("The Retribution holds it shut. The Meridian cannot jump while that ship lives."),
                     TEXT("Destroy the TFS Retribution to open the gate"));
        });
        return;
    }

    const bool bJammed = Act == 2 && BossOutpost.IsValid() && !BossOutpost->bDestroyed;
    if (!bThrough)
        Meridian->Spec.MaxSpeed = bJammed && FVector::Dist2D(Meridian->GetActorLocation(), Gate) < BlockedRange ? 30.f : Cruise;
    if (Act == 2 && !bJammed)
    {
        Act = 3;
        ResolveGoal("jammer", true);
        Announce(TEXT("THE GATE IS OPEN"), TEXT("The jammer is gone. Cover the Meridian until she jumps."), TEXT("Cover the Meridian until she jumps"));
    }
    if (!bThrough || Act < 3) return;
    if (Act == 3)
    {
        Act = 4;
        ResolveGoal("meridian", true);
        ObjectiveStations.Reset();
        for (const auto& Foe : HostileShips) if (Foe.IsValid() && !Foe->bDestroyed) Foe->TriggerWarpOut();
        Announce(TEXT("THE MERIDIAN IS THROUGH"), TEXT("The loyalists are breaking off."), TEXT("The loyalists are withdrawing"));
    }
    if (GetAliveHostilesCount() > 0) return;
    bool bAll = true;
    for (const auto& Ref : Marks) bAll &= Ref.IsValid() && !Ref->bDestroyed;
    ResolveGoal("crews", bAll);
    WinLateMission(TEXT("SAFE PASSAGE  —  VOSS IS WITH US"));
}

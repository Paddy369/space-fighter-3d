#include "Career.h"

#include "FleetCheckpoint.h"
#include "FighterPawn.h"
#include "FlightDisplay.h"
#include "GameConfig.h"
#include "GameMenu.h"
#include "Kismet/GameplayStatics.h"
#include "MissionMenu.h"
#include "MissionOneDirector.h"
#include "ShipCatalog.h"

namespace
{
    using Career::FBattle;
    using R = const UCampaignRecord&;
    using B = const FBattle&;

    int32 CountOf(R Record, std::initializer_list<const TCHAR*> Keys)
    {
        int32 Count = 0;
        for (const TCHAR* Key : Keys) Count += Record.Destroyed.FindRef(Key);
        return Count;
    }

    int32 CountOf(R Record, EShipFaction Side)
    {
        int32 Count = 0;
        for (const auto& Each : Record.Destroyed)
            if (const FShipSpec* Spec = FShipCatalog::Find(Each.Key); Spec && Spec->Faction == Side) Count += Each.Value;
        return Count;
    }

    bool InCampaign(B Now, int32 From) { return Now.Mission >= From && Now.Mission <= MissionMenu::Count; }

    int32 CountGrade(R Record, const TCHAR* Grade)
    {
        int32 Count = 0;
        for (const auto& Each : Record.Grades) Count += Each.Value == Grade;
        return Count;
    }
}

const Career::FMedal Career::Medals[] = {
    {TEXT("home"), TEXT("HOME GUARD"), TEXT("Hold Sirius Prime in Mission 1."), 0, 3, [](R, B Now){ return Now.bVictory && Now.Mission == 1; }},
    {TEXT("ace"), TEXT("ACE"), TEXT("Destroy 50 ships yourself."), 0, 5, [](R Record, B){ return Career::Kills(Record) >= 50; }},
    {TEXT("breaker"), TEXT("BREAKER"), TEXT("Shoot 30 batteries, drives or launch bays off large ships."), 0, 8, [](R Record, B){ return Record.PartsBroken >= 30; }},
    {TEXT("chain"), TEXT("CHAIN REACTION"), TEXT("Build a chain of eight kills."), 0, 7, [](R, B Now){ return Now.Chain >= 8; }},
    {TEXT("extra"), TEXT("EXTRA MILE"), TEXT("Meet ten bonus goals."), 0, 4, [](R Record, B){ return Record.BonusGoals >= 10; }},
    {TEXT("untouched"), TEXT("UNTOUCHED"), TEXT("Win Mission 5 or later with a full hull."), 1, 4, [](R, B Now){ return Now.bVictory && Now.bFullHull && InCampaign(Now, 5); }},
    {TEXT("giant"), TEXT("GIANT SLAYER"), TEXT("Destroy 25 carriers, battleships or stations yourself."), 1, 6, [](R Record, B){ return CountOf(Record, {TEXT("haven"), TEXT("bastion"), TEXT("outpost"), TEXT("fortress"), TEXT("hemlock"), TEXT("lotus"), TEXT("banyan"),
        TEXT("onyx"), TEXT("geode"), TEXT("monolith"), TEXT("zenith"), TEXT("solstice"), TEXT("helios")}) >= 25; }},
    {TEXT("nobody"), TEXT("NO ONE LEFT"), TEXT("Meet every goal of Mission 13."), 1, 3, [](R, B Now){ return Now.bVictory && Now.Mission == 13 && Now.bAllGoals; }},
    {TEXT("passage"), TEXT("SAFE CONDUCT"), TEXT("Lose none of Captain Voss's ships in Mission 17."), 1, 5, [](R, B Now){ return Now.bVictory && Now.Mission == 17 && Now.bAllGoals; }},
    {TEXT("rook"), TEXT("LAST DANCE"), TEXT("Beat Lieutenant Rook five times."), 1, 7, [](R Record, B){ return Record.AceWins >= 5; }},
    {TEXT("weeds"), TEXT("GARDENER"), TEXT("Destroy 60 Syrrith ships yourself."), 1, 5, [](R Record, B){ return CountOf(Record, EShipFaction::Syrrith) >= 60; }},
    {TEXT("stones"), TEXT("STONECUTTER"), TEXT("Destroy 60 Ozuun ships yourself."), 1, 6, [](R Record, B){ return CountOf(Record, EShipFaction::Ozuun) >= 60; }},
    {TEXT("drill"), TEXT("LIVE FIRE"), TEXT("Win a custom battle on Hard or Nightmare."), 1, 4, [](R, B Now){ return Now.bVictory && Now.Mission == MissionMenu::Custom && Now.Difficulty >= 2; }},
    {TEXT("sectors"), TEXT("EVERY SECTOR"), TEXT("Win every mission of the campaign."), 2, 8, [](R Record, B){ return Record.Grades.Num() >= MissionMenu::Count; }},
    {TEXT("centurion"), TEXT("CENTURION"), TEXT("Destroy 500 ships yourself."), 2, 8, [](R Record, B){ return Career::Kills(Record) >= 500; }},
    {TEXT("night"), TEXT("NIGHT WATCH"), TEXT("Reach wave 12 in The Long Night."), 2, 6, [](R, B Now){ return Now.Mission == MissionMenu::Endless && Now.Wave >= 12; }},
    {TEXT("ten"), TEXT("TEN STARS"), TEXT("Hold grade S in ten missions."), 2, 10, [](R Record, B){ return CountGrade(Record, TEXT("S")) >= 10; }},
    {TEXT("nightmare"), TEXT("NIGHTMARE"), TEXT("Win Mission 11 or later on the hardest level."), 2, 9, [](R, B Now){ return Now.bVictory && InCampaign(Now, 11) && Now.Difficulty >= 3; }},
    {TEXT("peace"), TEXT("PEACE"), TEXT("End the war."), 2, 12, [](R, B Now){ return Now.bVictory && Now.Mission == MissionMenu::Finale; }},
    {TEXT("fourth"), TEXT("FOUR FLEETS"), TEXT("Settle the older war."), 2, 12, [](R, B Now){ return Now.bVictory && Now.Mission == MissionMenu::Count; }},
};
const int32 Career::MedalCount = UE_ARRAY_COUNT(Medals);

int32 Career::Kills(const UCampaignRecord& Record)
{
    int32 Count = 0;
    for (const auto& Each : Record.Destroyed) Count += Each.Value;
    return Count;
}

TArray<int32> Career::Finish(UCampaignRecord& Record, const FBattle& Battle)
{
    ++Record.Battles;
    Record.Victories += Battle.bVictory;
    Record.ShipsLost += Battle.bShipLost;
    Record.BonusGoals += Battle.bVictory && Battle.bBonus;
    Record.BestChain = FMath::Max(Record.BestChain, Battle.Chain);
    Record.FlightSeconds += Battle.Seconds;
    TArray<int32> Won;
    for (int32 I = 0; I < MedalCount; ++I)
        if (!Record.Medals.Contains(Medals[I].Key) && Medals[I].Earned(Record, Battle))
        {
            Record.Medals.Add(Medals[I].Key);
            Won.Add(I);
        }
    return Won;
}

void AMissionOneDirector::CloseCareerBattle(bool bVictory, bool bBonus)
{
    NewMedals.Reset();
    if (CurrentMission == MissionMenu::School) return;
    const auto* Pilot = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0));
    Career::FBattle Fought;
    Fought.Mission = CurrentMission;
    Fought.Difficulty = int32(FSpaceGameConfig::Get().Difficulty);
    Fought.Chain = BestChain;
    Fought.Wave = EndlessWave;
    Fought.Seconds = MissionElapsedSec;
    Fought.bVictory = bVictory;
    Fought.bShipLost = Pilot && Pilot->CurrentHull <= 0.f;
    Fought.bFullHull = Pilot && Pilot->CurrentHull >= Pilot->MaxHull;
    Fought.bAllGoals = GoalGrade() >= 1.f;
    Fought.bBonus = bBonus;
    for (const FMissionGoal& Goal : Goals) Fought.bBonus |= Goal.bBonus && Goal.State == EGoalState::Done;
    NewMedals = Career::Finish(*LoadRecord(), Fought);
    BestChain = 0;
    SaveRecord();
}

namespace FlightDisplay
{
    // A star on a ribbon. Medals not yet won are only outlined.
    static void Medal(FDisplay& D, const Career::FMedal& Each, FVector2D C, float Size, bool bWon)
    {
        static const FLinearColor Metals[] = {{.72f,.30f,.12f}, {.52f,.66f,.80f}, {1.f,.62f,.10f}};
        const FLinearColor Metal = bWon ? Metals[Each.Tier] : Alpha(Muted,.35f);
        if (bWon)
        {
            const FLinearColor Ribbon = Each.Tier == 2 ? FLinearColor(.50f,.03f,.08f) : Each.Tier == 1 ? FLinearColor(.03f,.24f,.50f) : FLinearColor(.02f,.34f,.28f);
            D.Quad(C+FVector2D(-.42,-1.5)*Size,C+FVector2D(.42,-1.5)*Size,C+FVector2D(.30,-.5)*Size,C+FVector2D(-.30,-.5)*Size,Ribbon,Ribbon*1.5f);
            D.Box(C.X-Size*.08f,C.Y-Size*1.5f,Size*.16f,Size,Alpha(Ice,.5f));
            D.Disc(C,Size*1.3f,Alpha(Metal,.26f),Alpha(Metal,0.f));
        }
        for (int32 I = 0; I < Each.Points; ++I)
        {
            const float Turn = 360.f/Each.Points, At = I*Turn - 90.f;
            const float Waist = Each.Points > 6 ? .62f : Each.Points > 4 ? .46f : .34f;
            const FVector2D Tip = C + Polar(At,Size), Left = C + Polar(At-Turn*.5f,Size*Waist), Right = C + Polar(At+Turn*.5f,Size*Waist);
            if (bWon)
            {
                D.Tri(C,Left,Tip,Metal*1.25f);
                D.Tri(C,Tip,Right,Metal*.55f);
            }
            D.Line(Left,Tip,Metal,1.4f);
            D.Line(Tip,Right,Metal,1.4f);
        }
        D.Arc(C,Size*1.08f,0,360,Alpha(Metal,bWon ? 1.f : .6f),bWon ? 2.2f : 1.f);
    }

    void DrawNewMedals(FDisplay& D, const TArray<int32>& Won, float Top)
    {
        for (int32 I = 0; I < FMath::Min(4,Won.Num()); ++I)
        {
            const auto& Each = Career::Medals[Won[I]];
            const float X = D.W-416, Y = Top + I*96;
            D.Fade(X,Y,390,84,Alpha(Ink,.90f),Alpha(Panel,.90f));
            D.Box(X+387,Y,3,84,Amber);
            Medal(D,Each,{X+50,Y+47},25,true);
            D.Label(TEXT("MEDAL AWARDED"),X+98,Y+18,14,Amber);
            D.Title(Each.Name,X+98,Y+40,20,Ice,EAlign::Left,275);
            D.Label(Each.Text,X+98,Y+64,15,Muted,EAlign::Left,280);
        }
    }

    void DrawCareer(FDisplay& D, const UCampaignRecord& Record, int32 Selected, FVector2D Mouse)
    {
        const float X = D.W*.5f, Y = D.H*.5f;
        const int32 Minutes = FMath::FloorToInt(Record.FlightSeconds/60.f);
        const TPair<const TCHAR*, FString> Rows[] = {
            {TEXT("Ships destroyed"), FString::FromInt(Career::Kills(Record))},
            {TEXT("Batteries, drives and bays broken"), FString::FromInt(Record.PartsBroken)},
            {TEXT("Best chain"), FString::Printf(TEXT("x%d"),Record.BestChain)},
            {TEXT("Battles won"), FString::Printf(TEXT("%d / %d"),Record.Victories,Record.Battles)},
            {TEXT("Bonus goals met"), FString::FromInt(Record.BonusGoals)},
            {TEXT("Duels won against Rook"), FString::FromInt(Record.AceWins)},
            {TEXT("Own ships lost"), FString::FromInt(Record.ShipsLost)},
            {TEXT("Time in battle"), FString::Printf(TEXT("%d h %02d min"),Minutes/60,Minutes%60)},
        };
        float Row = Y-200;
        for (const auto& Each : Rows)
        {
            D.Box(X-596,Row-15,420,30,Alpha(Track,.44f));
            D.Label(Each.Key,X-582,Row,17,Muted,EAlign::Left,270);
            D.Title(Each.Value,X-190,Row,18,Ice,EAlign::Right,130);
            Row += 34;
        }
        D.Title(TEXT("MOST OFTEN DESTROYED"),X-596,Row+10,16,Cyan);
        TArray<TPair<FName,int32>> Prey = Record.Destroyed.Array();
        Prey.Sort([](const auto& A, const auto& C){ return A.Value > C.Value; });
        for (int32 I = 0; I < FMath::Min(4,Prey.Num()); ++I)
        {
            const FShipSpec* Spec = FShipCatalog::Find(Prey[I].Key);
            const float At = Row + 40 + I*28;
            D.Label(Spec ? Spec->DisplayName : Prey[I].Key.ToString(),X-582,At,17,Ice,EAlign::Left,190);
            D.Meter(X-380,At-4,140,8,1,float(Prey[I].Value)/FMath::Max(1,Prey[0].Value),Coral);
            D.Title(FString::FromInt(Prey[I].Value),X-190,At,17,Ice,EAlign::Right);
        }
        if (Prey.IsEmpty()) D.Label(TEXT("Nothing yet. Good hunting."),X-582,Row+40,17,Muted);

        int32 Count = 0;
        for (int32 I = 0; I < Career::MedalCount; ++I)
        {
            const FBox2D Cell = PauseMenuLayout::MedalCell(I);
            const bool bWon = Record.Medals.Contains(Career::Medals[I].Key), bActive = Selected == I || Cell.IsInside(Mouse);
            Count += bWon;
            D.Box(X+Cell.Min.X,Y+Cell.Min.Y,Cell.GetSize().X,Cell.GetSize().Y,Alpha(bActive ? Cyan : Track,bActive ? .20f : .36f));
            if (bActive) D.Box(X+Cell.Min.X,Y+Cell.Max.Y-3,Cell.GetSize().X,3,Cyan);
            Medal(D,Career::Medals[I],FVector2D(X,Y)+Cell.GetCenter()+FVector2D(0,-6),25,bWon);
            D.Title(Career::Medals[I].Name,X+Cell.GetCenter().X,Y+Cell.Max.Y-15,14,bWon ? Ice : Muted,EAlign::Center,Cell.GetSize().X-10);
        }
        D.Box(X-600,Y+258,1200,1,Alpha(Muted,.30f));
        if (Selected >= 0 && Selected < Career::MedalCount)
            D.Label(Career::Medals[Selected].Text,X-596,Y+299,19,Ice,EAlign::Left,620);
        D.Label(FString::Printf(TEXT("%d OF %d MEDALS"),Count,Career::MedalCount),X+340,Y+299,17,Amber,EAlign::Right);
        const FBox2D& Back = PauseMenuLayout::FooterBack;
        const bool bHot = Back.IsInside(Mouse);
        D.Box(X+Back.Min.X,Y+Back.Min.Y,Back.GetSize().X,Back.GetSize().Y,Alpha(Cyan,bHot ? .28f : .14f));
        D.Title(TEXT("BACK"),X+Back.GetCenter().X,Y+Back.GetCenter().Y,18,bHot ? Ice : Cyan,EAlign::Center);
    }
}

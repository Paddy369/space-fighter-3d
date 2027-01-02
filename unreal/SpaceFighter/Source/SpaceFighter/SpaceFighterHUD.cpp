#include "SpaceFighterHUD.h"

#include "AIShip.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "EngineUtils.h"
#include "FighterPawn.h"
#include "FlightDisplay.h"
#include "GameFramework/PlayerController.h"
#include "GameMenu.h"
#include "Kismet/GameplayStatics.h"
#include "MissionOneDirector.h"
#include "GameConfig.h"
#include "MissionMenu.h"
#include "Gamepad.h"
#include "PilotHulls.h"
#include "FleetCheckpoint.h"
#include "TargetShip.h"

namespace FlightDisplay
{
    // Canvas uses the UFont to choose a glyph cache even when a Slate
    // font descriptor supplies an explicit size. Keep it alive with the HUD.
    static UFont* LoadFace(UObject* Owner, const TCHAR* Filename)
    {
        const FString Path = FPaths::ProjectContentDir()/TEXT("Fonts")/Filename;
        if (!IFileManager::Get().FileExists(*Path))
        {
            UE_LOG(LogTemp, Error, TEXT("Missing instrument font %s"),*Path);
            return GEngine->GetMediumFont();
        }
        UFont* Face = NewObject<UFont>(Owner,NAME_None,RF_Transient);
        Face->FontCacheType = EFontCacheType::Runtime;
        Face->GetMutableInternalCompositeFont() = FCompositeFont(NAME_None,Path,
            EFontHinting::AutoLight,EFontLoadingPolicy::LazyLoad);
        return Face;
    }

    // Twin swept wings and a central ship, repeated in the cockpit and briefings.
    static void Emblem(FDisplay& D, FVector2D Center, float Size, FLinearColor Color)
    {
        for (float S : {-1.f,1.f})
        {
            D.Tri(Center+FVector2D(S,-.42)*Size,Center+FVector2D(.36*S,.52)*Size,
                  Center+FVector2D(.25*S,.06)*Size,Color);
            D.Tri(Center+FVector2D(.17*S,.52)*Size,Center+FVector2D(0,-.96)*Size,
                  Center+FVector2D(0,.29)*Size,Ice);
        }
    }

    static void MissionChooser(FDisplay& D, const AMissionOneDirector& M)
    {
        using namespace MissionMenu;
        const float X = D.W*.5f, Y = D.H*.5f;
        const FVector2D Center(X,Y);
        const FVector2D Mouse = M.GetMenuCursor();
        const int32 Selected = M.GetMissionSelection();
        const FBrief& Brief = Missions[Selected-1];

        D.Box(0,0,D.W,D.H,Alpha(Ink,.54f));
        D.Fade(X-644,Y-374,1288,748,Alpha(Panel,.99f),Alpha(Ink,.92f));
        D.Fade(X-644,Y-374,1288,2,Cyan,Alpha(Cyan,.12f));
        Emblem(D,{X-565,Y-301},31,Cyan);
        D.Label(FString::Printf(TEXT("KATURI EMPIRE    /    KFS VENGEANCE    /    %d MISSIONS"), Count),X-505,Y-328,16,Cyan);
        D.Title(TEXT("SELECT MISSION"),X-507,Y-292,35,Ice);
        D.Box(X-600,Y-250,1200,1,Alpha(Muted,.38f));
        const FBox2D& Level = MissionMenu::Difficulty;
        const bool LevelHot = Level.IsInside(Mouse);
        const float LevelY = Y+Level.GetCenter().Y+9;
        D.Box(X+Level.Min.X,Y+Level.Min.Y,Level.GetSize().X,Level.GetSize().Y,Alpha(Amber,LevelHot ? .22f : .10f));
        D.Label(TEXT("DIFFICULTY"),X+Level.GetCenter().X,Y+Level.Min.Y+13,13,Muted,EAlign::Center);
        D.Title(TEXT("<"),X+Level.Min.X+20,LevelY,19,Amber,EAlign::Center);
        D.Title(FSpaceGameConfig::DifficultyName(FSpaceGameConfig::GetSelectedDifficulty()),
                X+Level.GetCenter().X,LevelY,19,LevelHot ? Ice : Amber,EAlign::Center);
        D.Title(TEXT(">"),X+Level.Max.X-20,LevelY,19,Amber,EAlign::Center);
        if (M.IsOpeningMenu())
        {
            const bool OptHot = OpenOptions.IsInside(Mouse);
            D.Box(X+OpenOptions.Min.X,Y+OpenOptions.Min.Y,OpenOptions.GetSize().X,OpenOptions.GetSize().Y,
                  Alpha(Cyan,OptHot ? .28f : .13f));
            D.Box(X+OpenOptions.Min.X,Y+OpenOptions.Min.Y,3,OpenOptions.GetSize().Y,Cyan);
            D.Title(TEXT("OPTIONS"),X+OpenOptions.GetCenter().X,Y+OpenOptions.GetCenter().Y,
                    18,OptHot ? Ice : Cyan,EAlign::Center);

            const bool QuitHot = OpenQuit.IsInside(Mouse);
            D.Box(X+OpenQuit.Min.X,Y+OpenQuit.Min.Y,OpenQuit.GetSize().X,OpenQuit.GetSize().Y,
                  Alpha(Coral,QuitHot ? .28f : .13f));
            D.Box(X+OpenQuit.Min.X,Y+OpenQuit.Min.Y,3,OpenQuit.GetSize().Y,Coral);
            D.Title(TEXT("QUIT"),X+OpenQuit.GetCenter().X,Y+OpenQuit.GetCenter().Y,
                    18,QuitHot ? Ice : Coral,EAlign::Center);
        }
        else D.Title(TEXT("M    BACK"),X+573,Y-306,19,Back.IsInside(Mouse) ? Cyan : Ice,EAlign::Right);

        for (int32 I=1; I<=Total; ++I)
        {
            const FBox2D Bounds = Row(I);
            const float Top = Y + Bounds.Min.Y;
            const float H = Bounds.GetSize().Y;
            const float CY = Y + Bounds.GetCenter().Y;
            const bool Active = Selected == I;
            const bool Hover = Bounds.IsInside(Mouse);
            const FLinearColor Hue = Active ? Cyan : Hover ? Ice : Muted;
            D.Fade(X-600,Top,520,H,Alpha(Active ? Cyan : Track,Active ? .24f : Hover ? .90f : .45f),
                   Alpha(Cyan,Active ? .08f : .012f));
            if (Active)
            {
                D.Box(X-600,Top,4,H,Cyan);
                D.Tri({X-80,CY-7},{X-72,CY},{X-80,CY+7},Cyan);
            }
            if (I == Endless) D.Title(TEXT("SIM"),X-582,CY,14,Hue);
            else D.Title(FString::Printf(TEXT("%02d"),I),X-578,CY,18,Hue);
            D.Title(Missions[I-1].Name,X-518,CY,19,Active ? Ice : Hue,EAlign::Left,271);
            D.Label(Missions[I-1].Task,X-111,CY,14,Hue,EAlign::Right,131);
            if (M.HasMissionSave(I)) D.Diamond({X-541,CY},4,Mint);
            const FString Grade = M.GetGrade(I);
            if (!Grade.IsEmpty()) D.Title(Grade,X-94,CY,15,Grade == TEXT("S") ? Amber : Grade == TEXT("A") ? Mint : Muted,EAlign::Center);
        }

        // Plot each operation along the campaign route. The selected node
        // changes independently of the sector currently loaded in the world.
        const float L = X-16;
        const float NodeStep = 540.f / FMath::Max(1, Count - 1);
        for (int32 I=1; I<=Count; ++I)
        {
            const FVector2D Node(L+24+(I-1)*NodeStep,Y-196);
            if (I<Count) D.Line(Node+FVector2D(10,0),Node+FVector2D(NodeStep-10,0),Alpha(Muted,.45f));
            if (I == Selected)
            {
                D.Disc(Node,31,Alpha(Cyan,.4f),Alpha(Cyan,0));
                D.Arc(Node,12,0,360,Cyan,2);
            }
            D.Disc(Node,I == Selected ? 6 : 4,I == Selected ? Ice : Muted,I == Selected ? Cyan : Muted);
        }
        D.Label(Selected == Endless ? FString(TEXT("SIMULATION    /    SCORE ATTACK")) :
                FString::Printf(TEXT("OPERATION   %02d    /    %s"),Selected,Brief.Sector),L,Y-135,19,Cyan);
        D.Title(Brief.Name,L-2,Y-84,39,Ice,EAlign::Left,615);
        auto Paragraph = [&](const TCHAR* Text, float Top)
        {
            TArray<FString> Lines;
            D.Wrap(Text,21,609,Lines);
            for (int32 I=0; I<Lines.Num(); ++I)
                D.Label(Lines[I],L,Top+I*28,21,Ice,EAlign::Left,609);
        };
        Paragraph(Brief.Orders,Y-28);
        const UEndlessRecord* Record = Selected == Endless ? M.PeekEndlessRecord() : nullptr;
        if (Record && Record->Runs.Num())
        {
            D.Label(TEXT("BEST RUNS"),L,Y+52,17,Amber);
            for (int32 I=0; I<Record->Runs.Num(); ++I)
            {
                const FEndlessRun& Run = Record->Runs[I];
                const float Line = Y+80+I*26;
                const FLinearColor Tone = I ? Ice : Mint;
                D.Title(FString::FromInt(I+1),L+6,Line,17,Tone);
                D.Title(FString::Printf(TEXT("%06d"),Run.Score),L+44,Line,18,Tone);
                D.Label(FString::Printf(TEXT("WAVE   %02d"),Run.Wave),L+190,Line,17,Tone);
                D.Label(Run.Difficulty,L+330,Line,17,Muted);
            }
        }
        else
        {
            D.Label(TEXT("TACTICAL BRIEF"),L,Y+70,17,Amber);
            Paragraph(Brief.Intel,Y+105);
        }
        {
            using namespace PilotHulls;
            const FBox2D& Box = MissionMenu::Hull;
            const bool Over = Box.IsInside(Mouse);
            const FHull& Ship = All[M.GetPilotHull()];
            const float Left = X+Box.Min.X, Top = Y+Box.Min.Y;
            D.Box(Left,Top,Box.GetSize().X,Box.GetSize().Y,Alpha(Cyan,Over ? .24f : .10f));
            D.Box(Left,Top,4,Box.GetSize().Y,Cyan);
            D.Title(Ship.Name,Left+20,Top+24,20,Ice);
            D.Label(Gamepad::IsActive() ? TEXT("Y   SHIP") : TEXT("H   SHIP"),Left+Box.GetSize().X-14,Top+24,15,Cyan,EAlign::Right);
            FString Note = Ship.Summary;
            // Show what the next ship takes, until all are unlocked.
            const int32 Earned = M.CountTopGrades();
            for (const FHull& Each : All)
                if (Each.Unlock > Earned)
                {
                    Note = FString::Printf(TEXT("%s: win %d missions with A or S (%d)"),Each.Name,Each.Unlock,Earned);
                    break;
                }
            D.Label(Note,Left+20,Top+49,14,Muted,EAlign::Left,Box.GetSize().X-32);
        }
        const bool Hot = Launch.IsInside(Mouse);
        D.Box(X+Launch.Min.X,Y+Launch.Min.Y,Launch.GetSize().X,Launch.GetSize().Y,Alpha(Cyan,Hot ? .32f : .16f));
        D.Box(X+Launch.Min.X,Y+Launch.Min.Y,4,Launch.GetSize().Y,Cyan);
        D.Title(Gamepad::IsActive() ? TEXT("A   /   LAUNCH") : TEXT("ENTER   /   LAUNCH"),X+Launch.GetCenter().X,Y+Launch.GetCenter().Y,
                22,Hot ? Ice : Cyan,EAlign::Center);
        D.Label(Gamepad::IsActive() ? TEXT("D-PAD   Browse / Difficulty") : TEXT("UP / DOWN   Browse        LEFT / RIGHT   Difficulty"),X-600,Y+335,17,Muted);
        D.Diamond({X-160,Y+335},4,Mint);
        D.Label(TEXT("Fleet save"),X-145,Y+335,17,Muted);
        const FString RosterInfo = M.GetMissionRosterSummary(Selected);
        D.Label(RosterInfo.IsEmpty() ? TEXT("Local forces only") : RosterInfo,
                X+592,Y+335,16,M.HasMissionSave(Selected) ? Mint : Muted,EAlign::Right,620);

        // The game hides the system cursor for mouse steering.
        const FVector2D P = Center+Mouse;
        D.Tri(P,P+FVector2D(0,24),P+FVector2D(18,16),Ink);
        D.Tri(P,P+FVector2D(2,20),P+FVector2D(15,14),Ice);
    }

    static void Briefing(FDisplay& D, const AMissionOneDirector& M)
    {
        const bool Intro = M.Phase == EMissionPhase::IntroCutscene || M.IsEpilogue();
        const bool Won = M.Phase == EMissionPhase::Victory;
        const float Bar = FMath::Max(88.f,D.H*.094f);
        const float Lower = D.H - (Intro ? Bar : Bar+108.f);
        const FLinearColor Hue = Intro ? Cyan : Won ? Mint : Coral;
        D.Box(0,0,D.W,Bar,Alpha(Ink,.97f));
        D.Box(0,Lower,D.W,D.H-Lower,Alpha(Ink,.97f));
        for (float Y : {Bar-1.f,Lower})
        {
            D.Fade(0,Y,D.W*.5f,1.3f,Alpha(Hue,.09f),Alpha(Hue,.59f));
            D.Fade(D.W*.5f,Y,D.W*.5f,1.3f,Alpha(Hue,.59f),Alpha(Hue,.09f));
        }
        Emblem(D,{54,Bar*.5f},24.f,Hue);
        D.Label(M.CurrentMission == MissionMenu::Endless ? FString(TEXT("SIMULATION")) :
                FString::Printf(TEXT("MISSION   %02d   /   %d"),M.CurrentMission,MissionMenu::Count),94,Bar*.5f-12,16,Hue);
        D.Title(M.MissionTitle,94,Bar*.5f+11,19,Ice,EAlign::Left,294);
        const FString Headline = M.CaptionTitle == M.MissionTitle ?
            TEXT("MISSION BRIEFING") : M.CaptionTitle;
        if (!Headline.IsEmpty())
        {
            D.Title(Headline,D.W*.5f,Bar*.5f,30,Intro ? Ice : Hue,EAlign::Center,D.W-795);
            D.Box(D.W*.5f-26,Bar-3,52,3,Hue);
        }
        if (Intro)
        {
            D.Label(Gamepad::IsActive() ? TEXT("VIEW    MISSIONS         A") : TEXT("M    MISSIONS         SPACE  /  ENTER"),D.W-118,Bar*.5f,16,Muted,EAlign::Right);
            D.Box(D.W-101,Bar*.5f-12,1,24,Alpha(Cyan,.48f));
            D.Title(TEXT("SKIP"),D.W-33,Bar*.5f,17,Hue,EAlign::Right);
        }
        else
        {
            D.Label(FString::Printf(TEXT("%02d   KILLS"),M.Kills),D.W-193,Bar*.5f,17,Muted,EAlign::Right);
            D.Title(FString::Printf(TEXT("%06d"),M.Score),D.W-35,Bar*.5f,26,Hue,EAlign::Right);
        }

        TArray<FString> Lines;
        M.CaptionBody.ParseIntoArrayLines(Lines,false);
        const float Step = FMath::Min(30.f,(Bar-(Intro ? 9.f : 38.f))/FMath::Max(1,Lines.Num()));
        float Y = Lower + Bar*.5f - (Intro ? 0.f : 9.f) - (Lines.Num()-1)*Step*.5f;
        for (const FString& Line : Lines)
        {
            D.Label(Line,D.W*.5f,Y,FMath::Min(24.f,Step*.85f),Ice,EAlign::Center,D.W-180);
            Y += Step;
        }
        if (Won && !Intro) DrawRefits(D,M,Lower);
        if (!Intro && !M.IsEpilogue()) DrawNewMedals(D,M.NewMedals,Bar+24);
        if (M.IsEpilogue()) DrawEpilogue(D,const_cast<AMissionOneDirector&>(M));
        if (!Intro)
        {
            const int32 Seconds = FMath::FloorToInt(M.MissionElapsedSec);
            const int32 PilotKills = M.PlayerKills-M.StartPlayerKills;
            D.Title(FString::Printf(TEXT("GRADE   %s       /       PLAYER KILLS   %02d       /       FLEET KILLS   %02d       /       MISSION TIME   %02d:%02d"),
                *M.MissionGrade,PilotKills,M.Kills-M.StartKills-PilotKills,Seconds/60,Seconds%60),
                D.W*.5f,D.H-100,20,Hue,EAlign::Center,D.W-120);
            D.Label(M.DebriefFleet,D.W*.5f,D.H-69,17,Ice,EAlign::Center,D.W-120);
            int32 Done = 0, Offered = 0;
            FString BonusText;
            for (const FMissionGoal& Goal : M.GetGoals())
                if (Goal.bBonus)
                {
                    ++Offered;
                    Done += Goal.State == EGoalState::Done;
                    BonusText = Goal.Text.ToUpper();
                }
            if (Won && Offered)
                D.Label(Offered > 1 ? FString::Printf(TEXT("BONUS GOALS   %d / %d"),Done,Offered) :
                    FString::Printf(TEXT("BONUS %s   /   %s"),Done == Offered ? TEXT("COMPLETE") : TEXT("MISSED"),*BonusText),
                    D.W*.5f,D.H-123,16,Done == Offered ? Mint : Muted,EAlign::Center,D.W-120);
            D.Label(Won && M.CurrentMission < MissionMenu::Count ?
                    (Gamepad::IsActive() ? TEXT("A   NEXT MISSION          X   REPLAY          VIEW   MISSIONS") : TEXT("SPACE   NEXT MISSION          R   REPLAY          M   MISSIONS")) :
                    (Gamepad::IsActive() ? TEXT("X   RETRY          VIEW   MISSIONS") : TEXT("R   RETRY          M   MISSIONS")),D.W*.5f,D.H-27,17,Hue,EAlign::Center);
        }
    }

    static void MissionPanel(FDisplay& D, const AMissionOneDirector& M, float Banner)
    {
        int32 Alive = 0, Total = 0;
        float Integrity = 0;
        FString Station;
        M.GetObjectiveStationSummary(Alive,Total,Integrity,Station);
        const bool StationActive = Alive > 0 && Total > 0;
        if (const auto* Boss = M.GetAce() ? M.GetAce() : M.GetBossOutpost())
        {
            const float X = D.W*.5f;
            const auto Hue = Boss->PhasePulse > 0 ? Amber : Ice;
            D.Box(X-182,9,364,42,Alpha(Ink,.81f));
            const bool Shielded = Boss->IncomingDamageMultiplier < .4f;
            D.Title(Boss->DisplayName.ToUpper() + (Shielded ? TEXT("   /   SHIELDED") : TEXT("")),X,23,16,Shielded ? Amber : Hue,EAlign::Center,340);
            D.Meter(X-170,36,170,6,10,Boss->CurrentShield/FMath::Max(1.f,Boss->MaxShield),Cyan);
            D.Meter(X+2,36,170,6,10,Boss->CurrentHull/FMath::Max(1.f,Boss->MaxHull),
                    Boss->PhasePulse > 0 ? Amber : Boss->Faction == EShipFaction::Katuri ? Mint : Coral);
        }
        if (M.StationAlertUntil > M.GetWorld()->GetTimeSeconds())
        {
            D.Box(D.W-504,235,476,34,Alpha(Ink,.86f));
            D.Title(M.StationAlert,D.W-44,252,16,Amber,EAlign::Right,446);
        }
        TArray<FString> Goals;
        D.Wrap(M.ObjectiveText,18.f,391.f,Goals);
        const float Shift = 21.f*FMath::Max(0,Goals.Num()-1);
        const float Height = (StationActive ? 147.f : 116.f)+Shift;
        const float Width = 430.f;
        // Chamfer the outer corner and keep the open edge over the scene quiet.
        D.Fade(26,24,Width,Height-15,Alpha(Panel,.95f),Alpha(Panel,.76f));
        D.Quad({26,24+Height-15},{26+Width,24+Height-15},{26+Width-15,24+Height},{26,24+Height},
               Alpha(Panel,.95f),Alpha(Panel,.76f));
        D.Box(26,24,3,Height,Cyan);
        D.Fade(29,24,Width-3,1.2f,Alpha(Cyan,.6f),Alpha(Cyan,0));
        Emblem(D,{58,50},19,Cyan);
        D.Label(M.CurrentMission == MissionMenu::Endless ? FString(TEXT("SIM")) : FString::Printf(TEXT("M%02d"),M.CurrentMission),90,49,17,Cyan);
        D.Box(129,39,1,21,Alpha(Muted,.6f));
        D.Title(M.MissionTitle,144,49,21,Ice,EAlign::Left,202);
        const USpaceMenuSubsystem* Menu = USpaceMenuSubsystem::Get(M.GetWorld());
        const FString MissionKey = Menu ? Menu->GetKeyLabel(EFlightAction::MissionMenu) : TEXT("M");
        D.Label(FString::Printf(TEXT("%s   MISSIONS"), *MissionKey),436,49,15,Muted,EAlign::Right,82);
        for (int32 I=0; I<Goals.Num(); ++I)
        {
            D.Label(Goals[I],45,80+I*21,18,Ice,EAlign::Left,Width-39);
        }
        D.Fade(45,99+Shift,Width-40,1.3f,Alpha(Muted,.4f),Alpha(Muted,.08f));

        FString Fleet;
        switch (M.CurrentMission)
        {
            case 2:
                Fleet = FString::Printf(TEXT("ALLIES   %02d       JUMPED   %02d"),M.GetAliveAlliesCount(),M.EscapedAllies);
                break;
            case 4:
                Fleet = FString::Printf(TEXT("TRANSPORTS   %02d       ESCAPED   %02d"),
                                        M.GetAliveEnemyTransportsCount(),M.TransportsEscaped);
                break;
            case 7:
                Fleet = FString::Printf(TEXT("SUPPLIES   %d / %d       LOST   %d / %d"),
                                        M.SuppliesDelivered,M.SuppliesTotal,M.SuppliesLost,M.MaxSuppliesLost);
                break;
            default:
                Fleet = FString::Printf(TEXT("FLEET   %02d / %02d"),M.GetAliveAlliesCount(),M.InitialAllies);
                if (M.GetReserveCount()) Fleet += FString::Printf(TEXT("       RESERVE   %02d"),M.GetReserveCount());
                break;
        }
        D.Diamond({51,118+Shift},5.5f,Cyan,2);
        D.Label(Fleet,66,118+Shift,16,Cyan,EAlign::Left,235);
        D.Tri({329,112+Shift},{322,124+Shift},{336,124+Shift},Coral);
        D.Label(FString::Printf(TEXT("HOSTILES   %02d"),M.GetAliveHostilesCount()),343,118+Shift,16,
                FLinearColor(1.f,.31f,.18f));
        if (StationActive)
        {
            const FLinearColor Accent = M.CurrentMission == 6 || M.CurrentMission == 7 || M.CurrentMission == 13 || M.CurrentMission == 16 || M.CurrentMission == 17 ? Mint : Amber;
            if (Total > 1) Station += FString::Printf(TEXT("   %d / %d"),Alive,Total);
            D.Label(Station.ToUpper(),45,148+Shift,15,Accent,EAlign::Left,155);
            D.Meter(213,145+Shift,176,7,16,Integrity,Accent);
            D.Label(FString::Printf(TEXT("%.0f%%"),100*Integrity),436,148+Shift,16,Ice,EAlign::Right);
        }

        // Objective list for the scripted missions.
        float GoalY = 24+Height+20;
        for (const FMissionGoal& Goal : M.GetGoals())
        {
            const bool Active = Goal.State == EGoalState::Active;
            const FLinearColor Hue = !Active ? (Goal.State == EGoalState::Done ? Mint : Coral) : Goal.bBonus ? Cyan : Amber;
            D.Fade(26,GoalY-13,Width,26,Alpha(Panel,Active ? .88f : .62f),Alpha(Panel,Active ? .55f : .28f));
            D.Box(26,GoalY-13,3,26,Hue);
            if (Active) D.Diamond({51,GoalY},5,Hue,2);
            else if (Goal.State == EGoalState::Done)
            {
                D.Line({45,GoalY},{49,GoalY+5},Hue,2.4f);
                D.Line({49,GoalY+5},{57,GoalY-5},Hue,2.4f);
            }
            else
            {
                D.Line({46,GoalY-5},{56,GoalY+5},Hue,2.4f);
                D.Line({46,GoalY+5},{56,GoalY-5},Hue,2.4f);
            }
            D.Label((Goal.bBonus ? TEXT("Bonus: ") : TEXT("")) + Goal.Text,66,GoalY,16,Active ? Ice : Hue,EAlign::Left,290);
            FString Status;
            if (Goal.Needed) Status = FString::Printf(TEXT("%d / %d"),Goal.Count,Goal.Needed);
            if (Active && Goal.TimeLeft >= 0)
            {
                const int32 Left = FMath::CeilToInt(Goal.TimeLeft);
                Status = FString::Printf(TEXT("%d:%02d"),Left/60,Left%60);
            }
            if (Active && Goal.Progress > 0) D.Meter(366,GoalY-3.5f,76,7,8,Goal.Progress,Hue);
            else D.Title(Status,442,GoalY,15,Active && Goal.TimeLeft >= 0 && Goal.TimeLeft < 20 ? Coral : Hue,EAlign::Right);
            GoalY += 29;
        }

        // Separate tactical transmissions from the target and lead reticles.
        const float Right = D.W-28;
        const bool bHasReturning = M.GetReturningCount() > 0;
        const float RightStripW = bHasReturning ? 468.f : 350.f;
        D.Fade(Right-RightStripW,24,RightStripW,55,Alpha(Ink,.05f),Alpha(Panel,.92f));
        D.Label(TEXT("KILLS"),Right-257,50,16,Muted,EAlign::Right);
        D.Title(FString::Printf(TEXT("%02d"),M.Kills),Right-215,50,23,Ice,EAlign::Right);
        D.Box(Right-199,38,1.3f,24,Alpha(Muted,.5f));
        D.Label(TEXT("SCORE"),Right-131,50,16,Muted,EAlign::Right);
        D.Title(FString::Printf(TEXT("%06d"),M.Score),Right-14,50,24,Cyan,EAlign::Right,108);
        D.Box(Right-3,24,3,55,Cyan);
        if (const float Left = M.GetChainFraction(); Left > 0)
        {
            const float X = Right-RightStripW-112;
            D.Fade(X,30,102,43,Alpha(Ink,.1f),Alpha(Panel,.9f));
            D.Title(FString::Printf(TEXT("x%.2f"),M.GetChainMultiplier()),X+92,47,22,Amber,EAlign::Right);
            D.Box(X+6+86*(1-Left),65,86*Left,3,Amber);
        }
        if (bHasReturning)
        {
            D.Label(FString::Printf(TEXT("%02d RETURNING"),M.GetReturningCount()),Right-328,50,15,Mint,EAlign::Right);
        }
        if (Banner <= 0.f || M.CaptionTitle.IsEmpty()) return;
        const float A = FMath::Min(1.f,Banner*1.6f);
        TArray<FString> Lines;
        D.Wrap(M.CaptionBody,17.f,494.f,Lines);
        const float BoxHeight = 44.f + Lines.Num()*22;
        D.Fade(Right-518,91,518,BoxHeight,Alpha(Ink,.42f*A),Alpha(Ink,.88f*A));
        D.Box(Right-3,91,3,BoxHeight,Alpha(Amber,A));
        D.Title(M.CaptionTitle,Right-16,111,19,Alpha(Amber,A),EAlign::Right,474);
        for (int32 I=0; I<Lines.Num(); I++)
        {
            D.Label(Lines[I],Right-16,137+I*22,17,Alpha(Ice,A),EAlign::Right,494);
        }
    }

    static void RangePanel(FDisplay& D, const AFighterPawn& Pawn)
    {
        ATargetShip* Target = nullptr;
        float Nearest = TNumericLimits<float>::Max();
        for (TActorIterator<ATargetShip> It(Pawn.GetWorld()); It; ++It)
        {
            const float Dist = FVector::Distance(Pawn.GetActorLocation(),It->GetActorLocation());
            if (Dist < Nearest) { Target = *It; Nearest = Dist; }
        }
        if (!Target) return;
        D.Fade(26,24,390,117,Alpha(Panel,.94f),Alpha(Panel,.68f));
        D.Box(26,24,3,117,Cyan);
        D.Title(TEXT("FLIGHT RANGE"),46,51,22,Cyan);
        D.Label(TEXT("[   ]    CYCLE SHIP"),396,51,16,Muted,EAlign::Right);
        D.Label(Target->bDestroyed ? TEXT("Destroyed    /    Reset via ESC Menu") : Target->DisplayName,
                46,87,20,Ice);
        D.Title(FString::Printf(TEXT("%.0f m"),Nearest*.01f),396,87,17,Amber,EAlign::Right);
        D.Meter(46,114,351,7,18,Target->CurrentHealth/FMath::Max(1.f,Target->MaxHealth),Amber);
    }

    static void DrawMenuCursor(FDisplay& D, FVector2D Center, FVector2D Mouse)
    {
        if (Mouse.X < -1500.0) return;
        const FVector2D P = Center + Mouse;
        D.Tri(P, P + FVector2D(0, 24), P + FVector2D(18, 16), Ink);
        D.Tri(P, P + FVector2D(2, 20), P + FVector2D(15, 14), Ice);
    }

    static void PauseMenu(FDisplay& D, const AMissionOneDirector* M, const USpaceMenuSubsystem* Menu)
    {
        using namespace PauseMenuLayout;
        const float X = D.W * .5f, Y = D.H * .5f;
        const FVector2D Center(X, Y);
        const FVector2D Mouse = Menu ? Menu->GetMenuCursor() : FVector2D(-2000.0, -2000.0);
        const EPauseMenuTab Tab = Menu ? Menu->GetActiveTab() : EPauseMenuTab::Main;
        const int32 Selected = Menu ? Menu->GetSelectedIndex() : 0;
        const int32 Listening = Menu ? Menu->GetListeningAction() : -1;

        D.Box(0, 0, D.W, D.H, Alpha(Ink, .68f));
        D.Fade(X - 644, Y - 374, 1288, 748, Alpha(Panel, .98f), Alpha(Ink, .93f));
        D.Fade(X - 644, Y - 374, 1288, 2, Cyan, Alpha(Cyan, .14f));
        D.Box(X - 644, Y - 374, 110, 3, Cyan);
        Emblem(D, {X - 565, Y - 301}, 30, Cyan);

        const FString Subtitle = M
            ? FString::Printf(TEXT("MISSION %02d    /    %s    /    %s"), M->CurrentMission, *M->MissionTitle,
                FSpaceGameConfig::DifficultyName(FSpaceGameConfig::Get().Difficulty))
            : TEXT("FLIGHT RANGE    /    FREE FLIGHT");
        const TCHAR* HeaderTitle = Tab == EPauseMenuTab::Bindings ? TEXT("KEY BINDINGS")
            : Tab == EPauseMenuTab::Options ? TEXT("OPTIONS")
            : Tab == EPauseMenuTab::Career ? TEXT("SERVICE RECORD")
            : TEXT("FLIGHT PAUSED");
        D.Label(Subtitle, X - 505, Y - 328, 16, Cyan);
        D.Title(HeaderTitle, X - 507, Y - 292, 35, Ice);
        D.Box(X - 600, Y - 250, 1200, 1, Alpha(Muted, .38f));

        const bool HeaderHot = HeaderBack.IsInside(Mouse);
        const TCHAR* BackLabel = Tab == EPauseMenuTab::Main ? TEXT("ESC    RESUME") : TEXT("ESC    BACK");
        D.Box(X + HeaderBack.Min.X, Y + HeaderBack.Min.Y, HeaderBack.GetSize().X, HeaderBack.GetSize().Y,
              Alpha(Cyan, HeaderHot ? .26f : .12f));
        D.Title(BackLabel, X + HeaderBack.GetCenter().X, Y + HeaderBack.GetCenter().Y,
                18, HeaderHot ? Ice : Cyan, EAlign::Center);

        if (Tab == EPauseMenuTab::Main)
        {
            const TCHAR* Labels[MainItemCount] = {
                TEXT("RESUME FLIGHT"),
                M ? TEXT("RESTART MISSION") : TEXT("RESET ARENA"),
                M ? TEXT("SELECT MISSION") : TEXT("CYCLE SHIP"),
                TEXT("KEY BINDINGS"),
                TEXT("OPTIONS"),
                TEXT("SERVICE RECORD"),
                TEXT("QUIT TO DESKTOP"),
            };
            const FString MissionHint = M ? FString::Printf(TEXT("%d MISSIONS"), MissionMenu::Count) : TEXT("[  ]");
            const TCHAR* Hints[MainItemCount] = {
                TEXT("ESC"),
                TEXT("RESET"),
                *MissionHint,
                TEXT("REBIND"),
                TEXT("AUDIO / CAM"),
                TEXT("MEDALS"),
                TEXT("EXIT"),
            };
            for (int32 I = 0; I < MainItemCount; ++I)
            {
                const FBox2D B = MainButton(I);
                const bool Hot = B.IsInside(Mouse);
                const bool Active = Selected == I || Hot;
                const FLinearColor Accent = I == MainItemCount - 1 ? Coral : Cyan;
                D.Fade(X + B.Min.X, Y + B.Min.Y, B.GetSize().X, B.GetSize().Y,
                       Alpha(Active ? Accent : Track, Active ? .25f : .48f),
                       Alpha(Accent, Active ? .08f : .015f));
                if (Active)
                {
                    D.Box(X + B.Min.X, Y + B.Min.Y, 4, B.GetSize().Y, Accent);
                    D.Tri({X + B.Max.X, Y + B.GetCenter().Y - 7},
                          {X + B.Max.X + 8, Y + B.GetCenter().Y},
                          {X + B.Max.X, Y + B.GetCenter().Y + 7}, Accent);
                }
                D.Title(Labels[I], X + B.Min.X + 24, Y + B.GetCenter().Y, 21, Active ? Ice : Muted);
                D.Label(Hints[I], X + B.Max.X - 18, Y + B.GetCenter().Y, 15, Active ? Accent : Muted, EAlign::Right);
            }

            // Right side: live active controls summary reflecting current bindings.
            const float RX = X - 36;
            D.Box(RX - 32, Y - 210, 1, 452, Alpha(Muted, .28f));
            D.Title(TEXT("ACTIVE CONTROLS"), RX, Y - 196, 19, Cyan);
            auto KeyOf = [Menu](EFlightAction A, bool bSec = false, const TCHAR* Fallback = TEXT("?")) -> FString
            {
                return Menu ? Menu->GetKeyLabel(A, bSec) : FString(Fallback);
            };
            const TPair<FString, FString> Summary[] = {
                { KeyOf(EFlightAction::Thrust) + TEXT(" / ") + KeyOf(EFlightAction::Brake), TEXT("Thrust / Brake") },
                { Gamepad::IsActive() ? FString(TEXT("R-STICK / L-STICK")) : TEXT("MOUSE / ") + KeyOf(EFlightAction::TurnLeft) + TEXT(" ") + KeyOf(EFlightAction::TurnRight), TEXT("Steer and aim / Slide") },
                { KeyOf(EFlightAction::Flip), TEXT("180° loop reversal") },
                { KeyOf(EFlightAction::Climb) + TEXT(" / ") + KeyOf(EFlightAction::Dive), TEXT("Climb / Dive (holds altitude)") },
                { KeyOf(EFlightAction::Boost), TEXT("Afterburner boost") },
                { KeyOf(EFlightAction::ToggleCamera) + (Gamepad::IsActive() ? TEXT(" / — / L3") : TEXT(" / WHEEL / N")), TEXT("Camera / Zoom / Radar range") },
                { KeyOf(EFlightAction::FirePrimary, true), TEXT("Fire primary weapon") },
                { KeyOf(EFlightAction::FireSalvo, true), TEXT("Fire twin salvo") },
                { KeyOf(EFlightAction::TargetLock, true), TEXT("Cycle target lock") },
                { (Gamepad::IsActive() ? TEXT("") : TEXT("F1–F4 / ")) + KeyOf(EFlightAction::CycleWeaponNext), TEXT("Select / Cycle weapon") },
                { KeyOf(EFlightAction::MissionMenu), TEXT("Select mission") },
            };
            for (int32 I = 0; I < UE_ARRAY_COUNT(Summary); ++I)
            {
                const float RowY = Y - 154 + I * 36.f;
                D.Label(Summary[I].Key, RX, RowY, 16, Amber, EAlign::Left, 210);
                D.Label(Summary[I].Value, RX + 224, RowY, 18, Ice, EAlign::Left, 405);
            }

            D.Box(X - 600, Y + 258, 1200, 1, Alpha(Muted, .30f));
            D.Label(Gamepad::IsActive() ? TEXT("D-PAD   Navigate       A   Select       B   Resume") : TEXT("UP / DOWN   Navigate       CLICK / ENTER   Select       ESC   Resume"),
                    X, Y + 286, 17, Ice, EAlign::Center);
            D.Label(TEXT("Webb imagery / NASA, ESA, CSA, STScI  ·  Planetary maps / NASA, Solar System Scope  ·  Full credits in ASSETS_CREDITS.md"),
                    X, Y + 324, 15, Muted, EAlign::Center, 1180);
        }
        else if (Tab == EPauseMenuTab::Bindings)
        {
            for (int32 I = 0; I < BindingCount; ++I)
            {
                const FBox2D B = BindingRow(I);
                const bool Hot = B.IsInside(Mouse);
                const bool Active = Selected == I || Hot;
                const bool bListen = Listening == I;
                const FLinearColor Accent = bListen ? Amber : Cyan;
                D.Fade(X + B.Min.X, Y + B.Min.Y, B.GetSize().X, B.GetSize().Y,
                       Alpha(Active || bListen ? Accent : Track, bListen ? .30f : Active ? .20f : .44f),
                       Alpha(Accent, bListen ? .10f : .02f));
                if (Active || bListen)
                {
                    D.Box(X + B.Min.X, Y + B.Min.Y, 4, B.GetSize().Y, Accent);
                }
                const EFlightAction Action = static_cast<EFlightAction>(I);
                D.Label(USpaceMenuSubsystem::GetActionTitle(Action),
                        X + B.Min.X + 20, Y + B.GetCenter().Y, 19, bListen ? Amber : (Active ? Ice : Muted));

                const FString KeyText = bListen
                    ? TEXT("PRESS KEY...")
                    : (Menu ? Menu->GetKeyLabel(Action, true) : TEXT("—"));
                const float PillW = 196.f;
                const float PillX = X + B.Max.X - PillW - 12.f;
                D.Box(PillX, Y + B.Min.Y + 6.f, PillW, B.GetSize().Y - 12.f,
                      Alpha(bListen ? Amber : Ink, bListen ? .28f : .72f));
                D.Title(KeyText, PillX + PillW * 0.5f, Y + B.GetCenter().Y,
                        16, bListen ? Amber : (Active ? Ice : Cyan), EAlign::Center, PillW - 16.f);
            }

            D.Box(X - 600, Y + 252, 1200, 1, Alpha(Muted, .30f));
            const bool ResetHot = FooterReset.IsInside(Mouse);
            D.Box(X + FooterReset.Min.X, Y + FooterReset.Min.Y, FooterReset.GetSize().X, FooterReset.GetSize().Y,
                  Alpha(Amber, ResetHot ? .28f : .14f));
            D.Box(X + FooterReset.Min.X, Y + FooterReset.Min.Y, 4, FooterReset.GetSize().Y, Amber);
            D.Title(TEXT("RESET DEFAULTS"), X + FooterReset.GetCenter().X, Y + FooterReset.GetCenter().Y,
                    18, ResetHot ? Ice : Amber, EAlign::Center);

            const TCHAR* Prompt = Listening >= 0
                ? TEXT("PRESS ANY KEY OR MOUSE BUTTON TO BIND   ·   ESC TO CANCEL")
                : TEXT("CLICK AN ACTION OR PRESS ENTER TO REBIND   ·   CHANGES SAVE AUTOMATICALLY");
            D.Label(Prompt, X + 24, Y + 299, 16, Listening >= 0 ? Amber : Muted, EAlign::Center, 650);

            const bool BackHot = FooterBack.IsInside(Mouse);
            D.Box(X + FooterBack.Min.X, Y + FooterBack.Min.Y, FooterBack.GetSize().X, FooterBack.GetSize().Y,
                  Alpha(Cyan, BackHot ? .28f : .14f));
            D.Box(X + FooterBack.Min.X, Y + FooterBack.Min.Y, 4, FooterBack.GetSize().Y, Cyan);
            D.Title(TEXT("BACK"), X + FooterBack.GetCenter().X, Y + FooterBack.GetCenter().Y,
                    18, BackHot ? Ice : Cyan, EAlign::Center);
        }
        else if (Tab == EPauseMenuTab::Career)
        {
            if (M) DrawCareer(D, *const_cast<AMissionOneDirector*>(M)->LoadRecord(), Selected, Mouse);
        }
        else // EPauseMenuTab::Options
        {
            for (int32 I = 0; I < OptionCount; ++I)
            {
                const FBox2D B = OptionRow(I);
                const bool Hot = B.IsInside(Mouse);
                const bool Active = Selected == I || Hot;
                D.Fade(X + B.Min.X, Y + B.Min.Y, B.GetSize().X, B.GetSize().Y,
                       Alpha(Active ? Cyan : Track, Active ? .20f : .44f),
                       Alpha(Cyan, Active ? .06f : .015f));
                if (Active) D.Box(X + B.Min.X, Y + B.Min.Y, 4, B.GetSize().Y, Cyan);
                D.Title(USpaceMenuSubsystem::GetOptionTitle(I),
                        X + B.Min.X + 20, Y + B.GetCenter().Y, 18, Active ? Ice : Muted, EAlign::Left, 272);

                const FBox2D Minus = OptionMinus(I);
                const FBox2D Val = OptionValue(I);
                const FBox2D Plus = OptionPlus(I);
                const bool MHot = Minus.IsInside(Mouse);
                const bool PHot = Plus.IsInside(Mouse);

                D.Box(X + Minus.Min.X, Y + Minus.Min.Y, Minus.GetSize().X, Minus.GetSize().Y,
                      Alpha(Cyan, MHot ? .30f : .14f));
                D.Title(TEXT("<"), X + Minus.GetCenter().X, Y + Minus.GetCenter().Y, 19, MHot ? Ice : Cyan, EAlign::Center);

                D.Box(X + Val.Min.X, Y + Val.Min.Y, Val.GetSize().X, Val.GetSize().Y, Alpha(Ink, .74f));
                D.Title(Menu ? Menu->GetOptionValueText(I) : TEXT("—"),
                        X + Val.GetCenter().X, Y + Val.GetCenter().Y, 17, Active ? Ice : Cyan, EAlign::Center, Val.GetSize().X - 12.f);

                D.Box(X + Plus.Min.X, Y + Plus.Min.Y, Plus.GetSize().X, Plus.GetSize().Y,
                      Alpha(Cyan, PHot ? .30f : .14f));
                D.Title(TEXT(">"), X + Plus.GetCenter().X, Y + Plus.GetCenter().Y, 19, PHot ? Ice : Cyan, EAlign::Center);
            }

            D.Box(X - 600, Y + 262, 1200, 1, Alpha(Muted, .30f));
            const bool ResetHot = FooterReset.IsInside(Mouse);
            D.Box(X + FooterReset.Min.X, Y + FooterReset.Min.Y, FooterReset.GetSize().X, FooterReset.GetSize().Y,
                  Alpha(Amber, ResetHot ? .28f : .14f));
            D.Box(X + FooterReset.Min.X, Y + FooterReset.Min.Y, 4, FooterReset.GetSize().Y, Amber);
            D.Title(TEXT("RESET OPTIONS"), X + FooterReset.GetCenter().X, Y + FooterReset.GetCenter().Y,
                    18, ResetHot ? Ice : Amber, EAlign::Center);

            const bool ReloadHot = FooterReload.IsInside(Mouse);
            D.Box(X + FooterReload.Min.X, Y + FooterReload.Min.Y, FooterReload.GetSize().X, FooterReload.GetSize().Y,
                  Alpha(Mint, ReloadHot ? .28f : .14f));
            D.Box(X + FooterReload.Min.X, Y + FooterReload.Min.Y, 4, FooterReload.GetSize().Y, Mint);
            D.Title(TEXT("RELOAD CONFIG"), X + FooterReload.GetCenter().X, Y + FooterReload.GetCenter().Y,
                    18, ReloadHot ? Ice : Mint, EAlign::Center);

            const FString ConfigBanner = Menu ? Menu->GetConfigStatusBanner() : FString();
            const int32 DescIdx = FMath::Clamp(Selected, 0, OptionCount - 1);
            D.Label(ConfigBanner.IsEmpty() ? FString(USpaceMenuSubsystem::GetOptionDescription(DescIdx)) : ConfigBanner,
                    X + 150, Y + 299, 15, ConfigBanner.IsEmpty() ? Ice : Mint, EAlign::Center, 410);

            const bool BackHot = FooterBack.IsInside(Mouse);
            D.Box(X + FooterBack.Min.X, Y + FooterBack.Min.Y, FooterBack.GetSize().X, FooterBack.GetSize().Y,
                  Alpha(Cyan, BackHot ? .28f : .14f));
            D.Box(X + FooterBack.Min.X, Y + FooterBack.Min.Y, 4, FooterBack.GetSize().Y, Cyan);
            D.Title(TEXT("BACK"), X + FooterBack.GetCenter().X, Y + FooterBack.GetCenter().Y,
                    18, BackHot ? Ice : Cyan, EAlign::Center);
        }

        DrawMenuCursor(D, Center, Mouse);
    }
}

void ASpaceFighterHUD::DrawHUD()
{
    Super::DrawHUD();
    if (!Canvas || Canvas->SizeX < 1 || Canvas->SizeY < 1 || !GetWorld()) return;
    if (!BodyFont) BodyFont = FlightDisplay::LoadFace(this,TEXT("BarlowSemiCondensed-SemiBold.ttf"));
    if (!TitleFont) TitleFont = FlightDisplay::LoadFace(this,TEXT("ChakraPetch-Bold.ttf"));
    if (!TitleFont || !BodyFont) return;
    if (const USpaceMenuSubsystem* Settings = USpaceMenuSubsystem::Get(GetWorld()))
        FlightDisplay::UseOptions(Settings->UsesSafeColors(), Settings->UsesLargeText());
    FlightDisplay::FDisplay Display(*Canvas,BodyFont,TitleFont);
    AMissionOneDirector* Mission = nullptr;
    if (TActorIterator<AMissionOneDirector> It(GetWorld()); It) Mission = *It;
    const USpaceMenuSubsystem* Menu = USpaceMenuSubsystem::Get(GetWorld());

    if (Mission && Mission->GetMissionSelection())
    {
        FlightDisplay::MissionChooser(Display,*Mission);
    }
    else if (UGameplayStatics::IsGamePaused(GetWorld()))
    {
        FlightDisplay::PauseMenu(Display,Mission,Menu);
    }
    else if (Mission && Mission->IsCutsceneActive())
    {
        FlightDisplay::Briefing(Display,*Mission);
        const bool bIntro = Mission->Phase == EMissionPhase::IntroCutscene;
        const float Bar = FMath::Max(88.f,Display.H*.094f);
        FlightDisplay::DrawComms(Display,*GetWorld(),{34,Display.H-Bar-(bIntro ? 0 : 108)-(Mission->GetRefitOffer().Num() ? 342 : 182)});
        LastWaveTitle.Empty();
    }
    else if (AFighterPawn* Pawn = Cast<AFighterPawn>(GetOwningPawn()))
    {
        if (APlayerController* PC = GetOwningPlayerController())
        {
            auto Smooth = [this](float& Previous,float Value,float Max)
            {
                const float Actual = Value/FMath::Max(1.f,Max);
                Previous = FMath::Max(Actual,FMath::FInterpTo(Previous,Actual,GetWorld()->GetDeltaSeconds(),3.5f));
                return Previous;
            };
            Display.ShieldTrail = Smooth(DisplayedShield,Pawn->CurrentShield,Pawn->MaxShield);
            Display.HullTrail = Smooth(DisplayedHull,Pawn->CurrentHull,Pawn->MaxHull);
            if (auto* Target = Pawn->GetLockedTarget())
            {
                if (PreviousTarget.Get() != Target) TargetShield = TargetHull = 0;
                Display.LockShieldTrail = Smooth(TargetShield,Target->CurrentShield,Target->MaxShield);
                Display.LockHullTrail = Smooth(TargetHull,Target->CurrentHull,Target->MaxHull);
            }
            PreviousTarget = Pawn->GetLockedTarget();
            FlightDisplay::DrawContacts(Display,*Pawn,*PC);
            if (Mission)
            {
                FlightDisplay::DrawGoalMarkers(Display,*Pawn,*PC,*Mission);
                FlightDisplay::DrawFloats(Display,*PC,*Mission);
            }
            Display.Flush();
        }
        if (Mission)
        {
            if (LastWaveTitle != Mission->CaptionTitle)
            {
                LastWaveTitle = Mission->CaptionTitle;
                BannerTime = 4.3f;
            }
            BannerTime = FMath::Max(0.f,BannerTime-GetWorld()->GetDeltaSeconds());
            FlightDisplay::MissionPanel(Display,*Mission,BannerTime);
        }
        else
        {
            FlightDisplay::RangePanel(Display,*Pawn);
        }
        FlightDisplay::DrawInstruments(Display,*Pawn,Mission);
        FlightDisplay::DrawComms(Display,*GetWorld(),{26,Display.H-378});
    }
    if (Menu && Menu->IsFpsCounterEnabled())
    {
        Display.Label(FString::Printf(TEXT("%.0f FPS"), Menu->GetSmoothedFps()),
                      Display.W - 28, 12, 14, FlightDisplay::Mint, FlightDisplay::EAlign::Right);
    }
    Display.Flush();
}

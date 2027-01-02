// The mission chooser: the list, the war map and the orders of the selected mission.
#include "FlightDisplay.h"

#include "CustomBattle.h"
#include "Engine/Texture2D.h"
#include "FleetCheckpoint.h"
#include "GameConfig.h"
#include "GameMenu.h"
#include "Gamepad.h"
#include "MissionMenu.h"
#include "MissionOneDirector.h"
#include "PilotHulls.h"

namespace
{
    using namespace FlightDisplay;

    // What lies around the route. A ring above zero draws a tilted ring of that radius.
    struct FBody { FVector2f At; float Radius; FLinearColor Lit; float Ring; };
    const FBody Bodies[] = {
        {{92,334}, 46, {.10f,.42f,.72f}, 0},   // Sirius Prime
        {{392,290}, 25, {.05f,.44f,.40f}, 0},  // Tarymar
        {{466,236}, 20, {.55f,.26f,.16f}, 30}, // Starbase 69
        {{536,306}, 23, {.62f,.47f,.22f}, 42}, // Saturn
        {{592,262}, 18, {.58f,.17f,.07f}, 0},  // Mars
        {{654,304}, 24, {.08f,.30f,.62f}, 0},  // Earth
        {{396,84}, 21, {.07f,.30f,.34f}, 0},   // Tarymar Deep
        {{930,122}, 38, {.60f,.09f,.05f}, 58}, // The Crown
        {{98,164}, 20, {.10f,.42f,.08f}, 0},   // The Hollow
        {{202,96}, 24, {.34f,.12f,.56f}, 34},  // The Still Point
    };
    // One label for each sector, beside its first mission.
    struct FPlace { int32 Mission; FVector2f Offset; EAlign Align; };
    const FPlace Places[] = {
        {1, {-58,44}, EAlign::Left}, {3, {0,44}, EAlign::Center}, {4, {-24,-6}, EAlign::Right}, {6, {0,38}, EAlign::Center},
        {7, {0,-34}, EAlign::Center}, {8, {0,38}, EAlign::Center}, {9, {0,-30}, EAlign::Center}, {10, {0,38}, EAlign::Center},
        {11, {24,10}, EAlign::Left}, {12, {24,4}, EAlign::Left}, {13, {22,8}, EAlign::Left}, {14, {0,28}, EAlign::Center},
        {15, {0,28}, EAlign::Center}, {16, {0,-32}, EAlign::Center}, {17, {0,-26}, EAlign::Center}, {18, {0,-58}, EAlign::Center},
        {20, {-20,26}, EAlign::Left}, {21, {40,-12}, EAlign::Left},
    };

    FLinearColor GradeHue(const FString& Grade)
    {
        return Grade == TEXT("S") ? Amber : Grade == TEXT("A") ? Mint : Ice;
    }

    void Button(FDisplay& D, FVector2D Centre, const FBox2D& Box, const TCHAR* Text, FLinearColor Hue, FVector2D Mouse, float Size = 18)
    {
        const bool bHot = Box.IsInside(Mouse);
        const FVector2D At = Centre + Box.Min, Span = Box.GetSize(), Mid = Centre + Box.GetCenter();
        D.Box(At.X, At.Y, Span.X, Span.Y, Alpha(Hue, bHot ? .32f : .14f));
        D.Box(At.X, At.Y, 3, Span.Y, Hue);
        D.Title(Text, Mid.X, Mid.Y, Size, bHot ? Ice : Hue, EAlign::Center, Span.X - 20);
    }

    void DrawMap(FDisplay& D, const AMissionOneDirector& M, FVector2D Centre, FVector2D Mouse)
    {
        using namespace MissionMenu;
        const FVector2D At = Centre + Map.Min, Span = Map.GetSize();
        const int32 Selected = M.GetMissionSelection() == Custom ? M.GetBattleSector() : M.GetMissionSelection();
        const float Pulse = .5f + .5f*FMath::Sin(FPlatformTime::Seconds()*3.2);
        static TWeakObjectPtr<UTexture2D> Sky;
        if (!Sky.IsValid()) Sky = LoadObject<UTexture2D>(nullptr, TEXT("/Game/Textures/T_Sky_SolDeep.T_Sky_SolDeep"));
        D.Box(At.X, At.Y, Span.X, Span.Y, Ink);
        D.Picture(Sky.Get(), At.X, At.Y, Span.X, Span.Y, {.04,.22}, {.92,.44}, FLinearColor(.34f,.42f,.58f,1.f));

        // Katuri space on the left, the Terran Empire on the right.
        D.Fade(At.X, At.Y, Span.X*.42f, Span.Y, Alpha(Cyan,.13f), Alpha(Cyan,0));
        D.Fade(At.X + Span.X*.5f, At.Y, Span.X*.5f, Span.Y, Alpha(Coral,0), Alpha(Coral,.12f));
        for (int32 I = 1; I < 10; ++I) D.Box(At.X + Span.X*I/10, At.Y, 1, Span.Y, Alpha(Ice,.045f));
        for (int32 I = 1; I < 4; ++I) D.Box(At.X, At.Y + Span.Y*I/4, Span.X, 1, Alpha(Ice,.045f));

        for (const FBody& Body : Bodies)
        {
            const FVector2D Mid = At + FVector2D(Body.At);
            D.Disc(Mid, Body.Radius*1.55f, Alpha(Body.Lit,.30f), Alpha(Body.Lit,0));
            D.Disc(Mid, Body.Radius, Body.Lit*.10f + FLinearColor(0,0,0,1), Body.Lit*.02f + FLinearColor(0,0,0,1));
            // The lit side, towards the upper left.
            const FVector2D Sun = Mid - FVector2D(.24,.24)*Body.Radius;
            D.Disc(Sun, Body.Radius*.74f, Alpha(Body.Lit*1.25f,.95f), Alpha(Body.Lit,0));
            if (Body.Ring > 0)
                for (int32 I = 0; I < 40; ++I)
                {
                    const FVector2D A = Polar(I*9.f, Body.Ring)*FVector2D(1,.28), B = Polar((I+1)*9.f, Body.Ring)*FVector2D(1,.28);
                    if (A.Y > 0 || FMath::Abs(A.X) > Body.Radius) D.Line(Mid + A, Mid + B, Alpha(Body.Lit*1.5f,.6f), 2.2f);
                }
        }

        // Solid where the fleet has been, dashed ahead.
        for (int32 I = 1; I < Count; ++I)
        {
            const FVector2D A = Centre + Node(I), B = Centre + Node(I + 1), Way = (B - A).GetSafeNormal();
            const FVector2D From = A + Way*(NodeRadius + 3), To = B - Way*(NodeRadius + 3);
            if (!M.GetGrade(I).IsEmpty()) { D.Line(From, To, Alpha(Cyan,.85f), 2.4f); continue; }
            const double Length = FVector2D::Distance(From, To);
            for (double Step = 0; Step < Length; Step += 11) D.Line(From + Way*Step, From + Way*FMath::Min(Length, Step + 5), Alpha(Ice,.32f), 1.5f);
        }

        int32 Won = 0, Hovered = 0;
        for (int32 I = 1; I <= Count; ++I)
        {
            const FVector2D Mid = Centre + Node(I);
            const FString Grade = M.GetGrade(I);
            const bool bActive = I == Selected, bHot = FVector2D::Distance(Node(I), Mouse) < NodeRadius;
            if (bHot) Hovered = I;
            Won += !Grade.IsEmpty();
            const FLinearColor Hue = bActive ? Cyan : Grade.IsEmpty() ? bHot ? Ice : Muted : GradeHue(Grade);
            if (bActive)
            {
                D.Disc(Mid, 44, Alpha(Cyan,.5f), Alpha(Cyan,0));
                D.Arc(Mid, 21 + 3*Pulse, 0, 360, Alpha(Cyan,1.f - .5f*Pulse), 2);
                for (int32 Side = 0; Side < 4; ++Side)
                {
                    const FVector2D Out = Polar(45.f + Side*90.f);
                    D.Line(Mid + Out*24, Mid + Out*34, Cyan, 2.4f);
                }
            }
            D.Disc(Mid, NodeRadius - 1, Alpha(Ink,.92f), Alpha(Ink,.92f));
            D.Arc(Mid, NodeRadius - 1, 0, 360, Hue, bActive || !Grade.IsEmpty() ? 2.2f : 1.3f);
            if (!Grade.IsEmpty()) D.Title(Grade, Mid.X, Mid.Y, 17, GradeHue(Grade), EAlign::Center);
            else D.Label(FString::FromInt(I), Mid.X, Mid.Y, 15, bActive || bHot ? Ice : Muted, EAlign::Center, 22);
            if (M.HasMissionSave(I)) D.Diamond(Mid + FVector2D(13,-13), 4, Mint, 2);
        }
        for (const FPlace& Place : Places)
        {
            const FVector2D Where = Centre + Node(Place.Mission) + FVector2D(Place.Offset);
            const bool bHere = Selected <= Count && FCString::Strcmp(Missions[Selected-1].Sector, Missions[Place.Mission-1].Sector) == 0;
            D.Label(Missions[Place.Mission-1].Sector, Where.X, Where.Y, 14, bHere ? Cyan : Alpha(Ice,.66f), Place.Align);
        }
        D.Label(FString::Printf(TEXT("MISSIONS WON   %d / %d          A OR S   %d"), Won, Count, M.CountTopGrades()), At.X + 16, At.Y + 20, 15, Muted);
        D.Label(TEXT("TERRAN EMPIRE"), At.X + Span.X - 16, At.Y + Span.Y - 18, 15, Alpha(Coral,.8f), EAlign::Right);
        if (Hovered && Hovered != Selected)
        {
            const FVector2D Tip = Centre + Node(Hovered) + FVector2D(0, Node(Hovered).Y < Map.Min.Y + 80 ? 36 : -36);
            D.Flush(); // Over the sector labels.
            D.Box(Tip.X - 120, Tip.Y - 15, 240, 30, Alpha(Ink,.95f));
            D.Title(FString::Printf(TEXT("%02d   %s"), Hovered, Missions[Hovered-1].Name), Tip.X, Tip.Y, 16, Ice, EAlign::Center, 224);
        }
        D.Box(At.X, At.Y, Span.X, 1, Alpha(Cyan,.5f));
        D.Box(At.X, At.Y + Span.Y, Span.X, 1, Alpha(Muted,.4f));
    }

    void DrawList(FDisplay& D, const AMissionOneDirector& M, FVector2D Centre, FVector2D Mouse)
    {
        using namespace MissionMenu;
        const float X = Centre.X + Row(1).Min.X, Width = Row(1).GetSize().X;
        D.Label(TEXT("TRAINING AND SIMULATION"), X, Centre.Y + Row(Count+1).Min.Y - 13, 15, Amber);
        for (int32 I = 1; I <= Total; ++I)
        {
            const FBox2D Bounds = Row(I);
            const float Top = Centre.Y + Bounds.Min.Y, H = Bounds.GetSize().Y, Mid = Centre.Y + Bounds.GetCenter().Y;
            const bool bActive = M.GetMissionSelection() == I, bHover = Bounds.IsInside(Mouse);
            const FLinearColor Hue = bActive ? Cyan : bHover ? Ice : Muted;
            D.Fade(X, Top, Width, H, Alpha(bActive ? Cyan : Track, bActive ? .24f : bHover ? .90f : .45f), Alpha(Cyan, bActive ? .08f : .012f));
            if (bActive)
            {
                D.Box(X, Top, 4, H, Cyan);
                D.Tri({X+Width,Mid-7}, {X+Width+8,Mid}, {X+Width,Mid+7}, Cyan);
            }
            if (I > Count) D.Title(TEXT("SIM"), X+14, Mid, 14, Hue);
            else D.Title(FString::Printf(TEXT("%02d"),I), X+16, Mid, 17, Hue);
            if (M.HasMissionSave(I)) D.Diamond({X+50,Mid}, 4, Mint);
            D.Title(Missions[I-1].Name, X+64, Mid, 18, bActive ? Ice : Hue, EAlign::Left, 236);
            D.Label(Missions[I-1].Task, X+Width-38, Mid, 14, Hue, EAlign::Right, 96);
            const FString Grade = M.GetGrade(I);
            if (!Grade.IsEmpty()) D.Title(Grade, X+Width-18, Mid, 15, GradeHue(Grade), EAlign::Center);
            if (I == School && M.HasPassedSchool())
            {
                D.Line({X+Width-25,Mid}, {X+Width-20,Mid+5}, Mint, 2.4f);
                D.Line({X+Width-20,Mid+5}, {X+Width-11,Mid-6}, Mint, 2.4f);
            }
        }
    }

    void DrawBattleSetup(FDisplay& D, const AMissionOneDirector& M, FVector2D Centre, FVector2D Mouse)
    {
        using namespace MissionMenu;
        const UCustomBattleSetup* Setup = M.GetBattle();
        if (!Setup) return;
        const float L = Centre.X + Map.Min.X, R = Centre.X + Launch.Min.X, Y = Centre.Y;
        const int32 Focus = M.GetBattleRow();
        const bool bOpen = Focus != INDEX_NONE;
        D.Label(TEXT("SIMULATION    /    BUILD YOUR OWN BATTLE"), L, Y+90, 18, Cyan);
        int32 Shown = FMath::Max(0, Focus);
        for (int32 I = 0; I < CustomBattle::Rows; ++I)
        {
            const FBox2D Box = CustomBattle::RowBox(I);
            const FVector2D At = Centre + Box.Min, Span = Box.GetSize();
            const float Mid = At.Y + Span.Y*.5f, Value = Centre.X + CustomBattle::ValueLeft, Right = At.X + Span.X;
            const bool bHot = Box.IsInside(Mouse), bActive = Focus == I;
            if (bHot) Shown = I;
            D.Fade(At.X, At.Y, Span.X, Span.Y, Alpha(bActive ? Cyan : Track, bActive ? .24f : bHot ? .9f : .45f), Alpha(Cyan, bActive ? .10f : .02f));
            if (bActive) D.Box(At.X, At.Y, 4, Span.Y, Cyan);
            D.Title(CustomBattle::RowName(I), At.X + 18, Mid, 17, bActive ? Ice : bHot ? Ice : Muted, EAlign::Left, 200);
            const FLinearColor Hue = bActive || bHot ? Cyan : Alpha(Cyan,.6f);
            D.Title(TEXT("<"), Value + 20, Mid, 18, Hue, EAlign::Center);
            D.Title(TEXT(">"), Right - 20, Mid, 18, Hue, EAlign::Center);
            D.Title(CustomBattle::ValueText(I, I < Setup->Values.Num() ? Setup->Values[I] : 0), (Value + Right)*.5f, Mid, 18,
                    I == CustomBattle::Rows-1 ? Amber : Ice, EAlign::Center, 330);
        }
        D.Box(R-14, Y+84, 1, 296, Alpha(Muted,.28f));
        D.Label(CustomBattle::RowName(Shown), R, Y+96, 16, Amber);
        TArray<FString> Lines;
        D.Wrap(CustomBattle::RowHelp(Shown, Shown < Setup->Values.Num() ? Setup->Values[Shown] : 0), 19, 326, Lines);
        for (int32 I = 0; I < Lines.Num(); ++I) D.Label(Lines[I], R, Y+128+I*25, 19, Ice, EAlign::Left, 326);
        D.Label(!bOpen ? TEXT("Your last setup is kept.") : Gamepad::IsActive() ? TEXT("D-PAD   Change      B   List") : TEXT("ARROWS   Change      ESC   List"), R, Y+288, 16, Muted, EAlign::Left, 326);
        const TCHAR* Text = bOpen ? (Gamepad::IsActive() ? TEXT("A   /   START") : TEXT("ENTER   /   START")) :
            (Gamepad::IsActive() ? TEXT("A   /   SET UP") : TEXT("ENTER   /   SET UP"));
        Button(D, Centre, Launch, Text, Cyan, Mouse, 22);
    }

    void DrawOrders(FDisplay& D, const AMissionOneDirector& M, FVector2D Centre, FVector2D Mouse)
    {
        using namespace MissionMenu;
        const int32 Selected = M.GetMissionSelection();
        const FBrief& Brief = Missions[Selected-1];
        const float L = Centre.X + Map.Min.X, R = Centre.X + Launch.Min.X, Y = Centre.Y;
        if (Selected == Custom) return DrawBattleSetup(D, M, Centre, Mouse);
        D.Label(Selected > Count ? FString(TEXT("SIMULATION    /    ")) + Brief.Task :
                FString::Printf(TEXT("OPERATION   %02d    /    %s"), Selected, Brief.Sector), L, Y+92, 18, Cyan);
        D.Title(Brief.Name, L-2, Y+130, 36, Ice, EAlign::Left, 660);
        auto Paragraph = [&](const TCHAR* Text, float Top)
        {
            TArray<FString> Lines;
            D.Wrap(Text, 20, 660, Lines);
            for (int32 I = 0; I < Lines.Num(); ++I) D.Label(Lines[I], L, Y+Top+I*26, 20, Ice, EAlign::Left, 660);
        };
        Paragraph(Brief.Orders, 174);
        D.Label(TEXT("TACTICAL BRIEF"), L, Y+244, 16, Amber);
        Paragraph(Brief.Intel, 272);
        D.Label(TEXT("FLEET"), L, Y+364, 16, Muted);
        D.Label(M.GetMissionRosterSummary(Selected), L+62, Y+364, 16, M.HasMissionSave(Selected) ? Mint : Muted, EAlign::Left, 590);

        D.Box(R-18, Y+84, 1, 296, Alpha(Muted,.28f));
        const UEndlessRecord* Record = Selected == Endless ? M.PeekEndlessRecord() : nullptr;
        if (Record && Record->Runs.Num())
        {
            D.Label(TEXT("BEST RUNS"), R, Y+96, 16, Amber);
            for (int32 I = 0; I < Record->Runs.Num(); ++I)
            {
                const FEndlessRun& Run = Record->Runs[I];
                const float Line = Y+130+I*34;
                const FLinearColor Tone = I ? Ice : Mint;
                D.Title(FString::FromInt(I+1), R, Line, 17, Tone);
                D.Title(FString::Printf(TEXT("%06d"),Run.Score), R+30, Line, 18, Tone);
                D.Label(FString::Printf(TEXT("WAVE   %02d"),Run.Wave), R+140, Line, 16, Tone);
                D.Label(Run.Difficulty, R+326, Line, 16, Muted, EAlign::Right, 96);
            }
        }
        else if (Selected <= Count)
        {
            const FString Grade = M.GetGrade(Selected);
            D.Label(TEXT("BEST GRADE"), R, Y+96, 16, Amber);
            D.Title(Grade.IsEmpty() ? TEXT("—") : Grade, R, Y+150, 62, Grade.IsEmpty() ? Alpha(Muted,.6f) : GradeHue(Grade));
            D.Label(Grade.IsEmpty() ? TEXT("Not won yet") : TEXT("Replay it for a better grade"), R, Y+204, 17, Muted);
        }
        Button(D, Centre, Launch, Gamepad::IsActive() ? TEXT("A   /   LAUNCH") : TEXT("ENTER   /   LAUNCH"), Cyan, Mouse, 22);
    }

    void DrawHull(FDisplay& D, const AMissionOneDirector& M, FVector2D Centre, FVector2D Mouse)
    {
        using namespace PilotHulls;
        const FBox2D& Box = MissionMenu::Hull;
        const FHull& Ship = All[M.GetPilotHull()];
        const float Left = Centre.X+Box.Min.X, Top = Centre.Y+Box.Min.Y, Width = Box.GetSize().X;
        D.Box(Left, Top, Width, Box.GetSize().Y, Alpha(Cyan, Box.IsInside(Mouse) ? .24f : .10f));
        D.Box(Left, Top, 4, Box.GetSize().Y, Cyan);
        D.Label(TEXT("YOUR SHIP"), Left+20, Top+21, 15, Muted);
        D.Title(Ship.Name, Left+112, Top+21, 20, Ice);
        D.Label(Gamepad::IsActive() ? TEXT("Y   CHANGE") : TEXT("H   CHANGE"), Left+Width-16, Top+21, 15, Cyan, EAlign::Right);
        FString Note = Ship.Summary;
        // Show what the next ship takes, until all are unlocked.
        const int32 Earned = M.CountTopGrades();
        for (const FHull& Each : All)
            if (Each.Unlock > Earned)
            {
                Note = FString::Printf(TEXT("%s: win %d missions with A or S (%d)"), Each.Name, Each.Unlock, Earned);
                break;
            }
        D.Label(Note, Left+20, Top+45, 15, Muted, EAlign::Left, Width-36);
    }
}

void FlightDisplay::MissionChooser(FDisplay& D, const AMissionOneDirector& M)
{
    using namespace MissionMenu;
    const FVector2D Centre(D.W*.5f, D.H*.5f), Mouse = M.GetMenuCursor();
    const float X = Centre.X, Y = Centre.Y;
    const bool bShips = M.GetMenuPage() == EPage::Ships;
    if (!bShips) D.Box(0, 0, D.W, D.H, Alpha(Ink,.54f));
    D.Fade(X-764, Y-428, 1528, bShips ? 78 : 856, Alpha(Panel,bShips ? .95f : .99f), Alpha(bShips ? Panel : Ink, bShips ? .95f : .94f));
    D.Fade(X-764, Y-428, 1528, 2, Cyan, Alpha(Cyan,.12f));
    Emblem(D, {X-712,Y-386}, 25, Cyan);
    D.Label(TEXT("KATURI EMPIRE    /    KFS VENGEANCE"), X-666, Y-407, 15, Cyan);
    D.Title(PageNames[int32(M.GetMenuPage())], X-668, Y-378, 30, Ice);
    for (int32 I = 0; I < int32(EPage::Count); ++I)
    {
        const FBox2D Box = Tab(I);
        const bool bActive = I == int32(M.GetMenuPage()), bHot = Box.IsInside(Mouse);
        D.Box(X+Box.Min.X, Y+Box.Min.Y, Box.GetSize().X, Box.GetSize().Y, Alpha(bActive ? Cyan : Track, bActive ? .24f : bHot ? .95f : .6f));
        D.Box(X+Box.Min.X, Y+Box.Max.Y-3, Box.GetSize().X, 3, Alpha(Cyan, bActive ? 1.f : .25f));
        D.Title(PageNames[I], X+Box.GetCenter().X, Y+Box.GetCenter().Y, 17, bActive || bHot ? Ice : Muted, EAlign::Center, 104);
    }

    const FBox2D& Level = MissionMenu::Difficulty;
    const bool bLevelHot = Level.IsInside(Mouse);
    const float LevelX = X + Level.GetCenter().X, LevelY = Y + Level.Min.Y + 34;
    D.Box(X+Level.Min.X, Y+Level.Min.Y, Level.GetSize().X, Level.GetSize().Y, Alpha(Amber, bLevelHot ? .22f : .10f));
    D.Label(TEXT("DIFFICULTY"), LevelX, Y+Level.Min.Y+12, 13, Muted, EAlign::Center);
    D.Title(TEXT("<"), X+Level.Min.X+20, LevelY, 19, Amber, EAlign::Center);
    D.Title(FSpaceGameConfig::DifficultyName(FSpaceGameConfig::GetSelectedDifficulty()), LevelX, LevelY, 19, bLevelHot ? Ice : Amber, EAlign::Center);
    D.Title(TEXT(">"), X+Level.Max.X-20, LevelY, 19, Amber, EAlign::Center);
    if (M.IsOpeningMenu())
    {
        Button(D, Centre, OpenOptions, TEXT("OPTIONS"), Cyan, Mouse);
        Button(D, Centre, OpenQuit, TEXT("QUIT"), Coral, Mouse);
    }
    else Button(D, Centre, Back, Gamepad::IsActive() ? TEXT("B    BACK") : TEXT("M    BACK"), Cyan, Mouse);

    if (bShips)
    {
        M.DrawArchive(D, Centre, Mouse);
        return DrawMenuCursor(D, Centre, Mouse);
    }
    DrawList(D, M, Centre, Mouse);
    DrawMap(D, M, Centre, Mouse);
    DrawOrders(D, M, Centre, Mouse);
    DrawHull(D, M, Centre, Mouse);

    if (M.GetBattleRow() != INDEX_NONE) D.Label(Gamepad::IsActive() ? TEXT("D-PAD   Change the setup") :
        TEXT("UP / DOWN   Row        LEFT / RIGHT   Change        CLICK   Pick a sector on the map"), X-740, Y+406, 16, Muted);
    else D.Label(Gamepad::IsActive() ? TEXT("D-PAD   Browse / Difficulty        LB / RB   Page") :
        TEXT("UP / DOWN   Browse        LEFT / RIGHT   Difficulty        CLICK   Select on the map        TAB   Page"), X-740, Y+406, 16, Muted);
    D.Diamond({X+636,Y+406}, 4, Mint);
    D.Label(TEXT("Fleet save"), X+740, Y+406, 16, Muted, EAlign::Right);
    // The game hides the system cursor for mouse steering.
    DrawMenuCursor(D, Centre, Mouse);
}

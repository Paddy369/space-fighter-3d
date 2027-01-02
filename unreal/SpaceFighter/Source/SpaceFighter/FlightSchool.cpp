// Flight school: one control after another, then a small mock fight.
#include "FlightSchool.h"

#include "AIShip.h"
#include "BattleAudio.h"
#include "FighterPawn.h"
#include "FleetCheckpoint.h"
#include "FleetCommand.h"
#include "FlightDisplay.h"
#include "GameConfig.h"
#include "GameFramework/PlayerController.h"
#include "GameMenu.h"
#include "Gamepad.h"
#include "Kismet/GameplayStatics.h"
#include "MissionMenu.h"
#include "MissionOneDirector.h"

using namespace FlightSchool;

namespace
{
    // Keys holds {Action} tokens, so that the card always shows the current bindings.
    struct FPart { const TCHAR* Keys; const TCHAR* PadKeys; const TCHAR* Name; };
    struct FLesson { const TCHAR* Title; const TCHAR* Text; FPart Parts[MaxParts]; };
    const FLesson Lessons[] = {
        {TEXT("THROTTLE"), TEXT("Your ship drifts when you let go. Fly forward, then brake to stop it."),
            {{TEXT("{Thrust}"), nullptr, TEXT("Fly forward")}, {TEXT("{Brake}"), nullptr, TEXT("Brake")}}},
        {TEXT("SLIDE"), TEXT("Slide to either side to dodge without turning away from your target."),
            {{TEXT("{TurnLeft}"), nullptr, TEXT("Slide left")}, {TEXT("{TurnRight}"), nullptr, TEXT("Slide right")}}},
        {TEXT("AIM AND FIRE"), TEXT("The nose follows your aim. Shoot at the small marker ahead of a moving ship."),
            {{TEXT("MOUSE"), TEXT("R-STICK"), TEXT("Point at a drone")}, {TEXT("{FirePrimary}"), nullptr, TEXT("Destroy three drones")}}},
        {TEXT("HEAT"), TEXT("Fire until the heat bar turns amber, then let go. A timed vent cools the gun and charges your next shots."),
            {{TEXT("{FirePrimary}"), nullptr, TEXT("Hold until amber")}, {TEXT("LET GO"), TEXT("LET GO"), TEXT("Vent in time")}}},
        {TEXT("CLIMB AND DIVE"), TEXT("Enemy shots cross one plane. Leave it to dodge them. Your ship holds its new height."),
            {{TEXT("{Climb}"), nullptr, TEXT("Climb")}, {TEXT("{Dive}"), nullptr, TEXT("Dive")}}},
        {TEXT("AFTERBURNER"), TEXT("Boost to reach a fight or to leave one. The tank refills by itself."),
            {{TEXT("{Boost}"), nullptr, TEXT("Boost")}, {}}},
        {TEXT("LOOP REVERSAL"), TEXT("Someone on your tail? Loop over and face them."),
            {{TEXT("{Flip}"), nullptr, TEXT("Loop around")}, {}}},
        {TEXT("TARGETS"), TEXT("Lock a ship to see its shield, its hull and where to aim. Each tap picks the next one."),
            {{TEXT("{TargetLock}"), nullptr, TEXT("Change target twice")}, {}}},
        {TEXT("WEAPONS"), TEXT("Pickups load beams, bolts and rockets with limited shots. We have put rockets aboard."),
            {{TEXT("{CycleWeaponNext}"), nullptr, TEXT("Switch to rockets")}, {TEXT("{FirePrimary}"), nullptr, TEXT("Fire three times")}}},
        {TEXT("TWIN SALVO"), TEXT("Two heavy shots that need no ammunition and recharge in about a second."),
            {{TEXT("{FireSalvo}"), nullptr, TEXT("Fire the salvo")}, {}}},
        {TEXT("WING ORDERS"), TEXT("Wingmen follow your orders. The third order calls them into formation, the fourth lets them fight freely."),
            {{TEXT("1"), TEXT("D-PAD UP"), TEXT("Attack my target")}, {TEXT("2"), TEXT("D-PAD RIGHT"), TEXT("Cover me")}}},
        {TEXT("CAMERA"), TEXT("Fly with a tactical view from above or close behind your ship, whichever you prefer."),
            {{TEXT("{ToggleCamera}"), nullptr, TEXT("Change the view")}, {TEXT("{ToggleCamera}"), nullptr, TEXT("Change it back")}}},
        {TEXT("MOCK FIGHT"), TEXT("Five Terran fighters with live guns. Use everything you have learned."),
            {{TEXT("{FirePrimary}"), nullptr, TEXT("Destroy the patrol")}, {}}},
    };
    static_assert(UE_ARRAY_COUNT(Lessons) == int32(EStep::Count));
    constexpr int32 PatrolSize = 5;

    FString KeyText(const FPart& Part, const USpaceMenuSubsystem* Menu)
    {
        FString Text = Gamepad::IsActive() && Part.PadKeys ? Part.PadKeys : Part.Keys;
        for (int32 I = 0; Menu && I < int32(EFlightAction::Count); ++I)
        {
            const auto Action = static_cast<EFlightAction>(I);
            const FString Token = TEXT("{") + USpaceMenuSubsystem::GetActionId(Action).ToString() + TEXT("}");
            if (Text.Contains(Token)) Text.ReplaceInline(*Token, *Menu->GetKeyLabel(Action, true));
        }
        return Text;
    }
}

void AMissionOneDirector::SetupSchool()
{
    MissionDropChance = 0.f; // A pickup would switch weapons in the middle of a lesson.
    StartLesson(EStep::Throttle);
    Announce(TEXT("FLIGHT SCHOOL"), TEXT("Follow the card on the left. Leave at any time through the mission list."), TEXT("Learn to fly and fight"));
}

void AMissionOneDirector::StartLesson(EStep Step)
{
    School = FState();
    School.Step = Step;
    AFighterPawn* Player = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0));
    if (!Player) return;
    School.View = Player->GetCameraStyle();
    Player->CurrentHull = Player->MaxHull;
    Player->CurrentBoost = Player->MaxBoost;
    Player->ChargedShots = 0;
    Player->Heat = 0.f;
    Player->bOverheated = false;
    if (Step == EStep::Weapons)
    {
        Player->ActiveWeaponMode = EPilotWeaponMode::Pulse;
        Player->BeamAmmo = Player->BoltAmmo = 0;
        Player->RocketAmmo = School.Ammo = 12;
    }
    else if (Step == EStep::Heat || Step == EStep::Gunnery) Player->ActiveWeaponMode = EPilotWeaponMode::Pulse;

    const FVector Here = ObjectiveCentre(), Ahead = Player->GetActorForwardVector().GetSafeNormal2D();
    if (Step == EStep::Orders && CountFleet() < 3)
        WarpGroup(EShipFaction::Katuri, {TEXT("mite"), TEXT("scarab"), TEXT("scarab"), TEXT("mite")}, Here - Ahead*7000., Here + Ahead*30000.);
    if (Step == EStep::Fight)
    {
        ConfigureMissionDropTable(CurrentMission);
        for (const auto& Drone : HostileShips) if (Drone.IsValid()) Drone->Destroy();
        HostileShips.Reset();
        WarpGroup(EShipFaction::Terran, {TEXT("kestrel"), TEXT("dart"), TEXT("dart"), TEXT("kestrel"), TEXT("hornet")}, Here + Ahead*34000., Here);
        Announce(TEXT("MOCK FIGHT"), TEXT("A Terran patrol is warping in. Losing your ship only starts the fight again."), TEXT("Win the mock fight"));
        Story(TEXT("Fight"), .6f);
    }
}

// Unarmed Petrels circling ahead of the pilot.
void AMissionOneDirector::KeepDrones(int32 Number)
{
    const AActor* Pilot = UGameplayStatics::GetPlayerPawn(GetWorld(), 0);
    for (int32 Missing = Number - GetAliveHostilesCount(); Missing > 0 && Pilot; --Missing)
    {
        const FVector Ahead = Pilot->GetActorForwardVector().GetSafeNormal2D();
        const FVector Home = ObjectiveCentre() + Ahead.RotateAngleAxis(-34. + 34.*(Missing % 3), FVector::UpVector)*13000.;
        AAIShip* Drone = SpawnFleetShip(TEXT("petrel"), EShipFaction::Terran, Home, (-Ahead).Rotation(), false, false, TEXT("Target Drone"));
        if (!Drone) return;
        Drone->Behavior = EAIBehavior::Patrol;
        Drone->HomeLocation = Home;
        Drone->PatrolRadius = 2600.f;
        Drone->SetDurability(70.f, 0.f);
    }
}

void AMissionOneDirector::UpdateSchool(float Dt)
{
    AFighterPawn* Player = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0));
    APlayerController* PC = GetWorld()->GetFirstPlayerController();
    const USpaceMenuSubsystem* Menu = USpaceMenuSubsystem::Get(GetWorld());
    if (!Player || !PC || !Menu || School.bDown) return;
    School.Age += Dt;
    float (&Part)[MaxParts] = School.Parts;
    auto Down = [&](EFlightAction Action) { return Menu->IsActionDown(*PC, Action); };
    auto Hold = [&](int32 Index, bool bUsed, float Seconds)
    {
        if (bUsed) Part[Index] = FMath::Min(1.f, Part[Index] + Dt/Seconds);
    };

    if (School.Done <= 0.f) switch (School.Step)
    {
    case EStep::Throttle:
        Hold(0, Down(EFlightAction::Thrust), .8f);
        Hold(1, Part[0] >= 1.f && Down(EFlightAction::Brake), .4f);
        break;
    case EStep::Slide:
    {
        const float Stick = Gamepad::IsActive() ? float(Gamepad::Stick(*PC, false).X) : 0.f;
        Hold(0, Down(EFlightAction::TurnLeft) || Stick < -.4f, .4f);
        Hold(1, Down(EFlightAction::TurnRight) || Stick > .4f, .4f);
        break;
    }
    case EStep::Gunnery:
    {
        const int32 Shot = Kills - StartKills;
        KeepDrones(3 - Shot);
        bool bOnTarget = false;
        for (const auto& Drone : HostileShips)
            bOnTarget |= Drone.IsValid() && !Drone->bArriving && FVector::DotProduct(Player->GetActorForwardVector(),
                (Drone->GetActorLocation() - Player->GetActorLocation()).GetSafeNormal()) > .98;
        Hold(0, bOnTarget, .3f);
        Part[1] = FMath::Min(1.f, Shot/3.f);
        if (Part[1] >= 1.f) Part[0] = 1.f;
        break;
    }
    case EStep::Heat:
    {
        if (Player->bOverheated) { Part[0] = 0.f; School.bSpoiled = true; }
        else Part[0] = FMath::Max(Part[0], FMath::Min(1.f, Player->Heat/FSpaceGameConfig::Get().PlayerHeatVent));
        if (Part[0] >= 1.f && Player->ChargedShots > 0) Part[1] = 1.f;
        break;
    }
    case EStep::Altitude:
        Hold(0, Down(EFlightAction::Climb), .7f);
        Hold(1, Down(EFlightAction::Dive), .7f);
        break;
    case EStep::Boost: Hold(0, Player->IsBoosting(), .9f); break;
    case EStep::Loop: if (Player->IsFlipping()) Part[0] = 1.f; break;
    case EStep::Targets:
        KeepDrones(3);
        if (Menu->WasActionPressed(*PC, EFlightAction::TargetLock) && Player->GetLockedTarget()) Part[0] += .5f;
        break;
    case EStep::Weapons:
        KeepDrones(2);
        if (Player->ActiveWeaponMode == EPilotWeaponMode::Rockets) Part[0] = 1.f;
        Part[1] = FMath::Clamp((School.Ammo - Player->RocketAmmo)/3.f, 0.f, 1.f);
        break;
    case EStep::Salvo: if (Player->GetSalvoReadyFraction() < 1.f) Part[0] = 1.f; break;
    case EStep::Orders:
    {
        KeepDrones(3);
        const EWingOrder Order = GetWorld()->GetSubsystem<UFleetCommandSubsystem>()->GetOrder();
        if (Order == EWingOrder::Attack) Part[0] = 1.f;
        if (Order == EWingOrder::Cover) Part[1] = 1.f;
        break;
    }
    case EStep::Camera:
        if (Player->GetCameraStyle() != School.View) (Part[0] < 1.f ? Part[0] : Part[1]) = 1.f;
        School.View = Player->GetCameraStyle();
        break;
    default:
        Part[0] = School.Age < 1.f ? 0.f : 1.f - FMath::Min(1.f, float(GetAliveHostilesCount())/PatrolSize);
        break;
    }

    const bool bSkip = PC->WasInputKeyJustPressed(EKeys::Enter) && !Menu->IsKeyBoundToAnyAction(EKeys::Enter);
    const FLesson& Lesson = Lessons[int32(School.Step)];
    bool bDone = true;
    for (int32 I = 0; I < MaxParts; ++I) bDone &= !Lesson.Parts[I].Keys || Part[I] >= 1.f;
    if (School.Done <= 0.f && bDone)
    {
        School.Done = DoneSeconds;
        UBattleAudio::PlayLocal(GetWorld(), TEXT("UIConfirm"), .4f);
    }
    if (!bSkip && (School.Done <= 0.f || (School.Done -= Dt) > 0.f)) return;
    if (School.Step != EStep::Fight) return StartLesson(EStep(int32(School.Step) + 1));
    if (bSkip && !bDone) return; // The fight itself has to be won.

    EnterEndPhase(EMissionPhase::Victory, TEXT("CLEARED TO FLY"), TEXT("You know every control. Sirius Prime needs you."));
    MissionGrade = TEXT("PASSED");
    if (!LoadRecord()->bSchool)
    {
        LoadRecord()->bSchool = true;
        SaveRecord();
    }
    UE_LOG(LogTemp, Display, TEXT("Flight school passed in %.0fs"), MissionElapsedSec);
}

bool AMissionOneDirector::HasPassedSchool() const
{
    return CampaignRecord && CampaignRecord->bSchool;
}

// Losing the mock fight only starts it again.
void AMissionOneDirector::RetrySchool()
{
    if (School.bDown) return;
    School.bDown = true;
    After(1.8f, [this]
    {
        AFighterPawn* Player = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0));
        if (!Player) return;
        Player->ResetFlightState(FTransform(Player->GetActorRotation(), ObjectiveCentre()));
        StartLesson(School.Step);
    });
}

void FlightDisplay::DrawLesson(FDisplay& D, const AMissionOneDirector& M)
{
    if (M.CurrentMission != MissionMenu::School || M.IsCutsceneActive()) return;
    const FState& Now = M.GetSchool();
    const FLesson& Lesson = Lessons[int32(Now.Step)];
    const USpaceMenuSubsystem* Menu = USpaceMenuSubsystem::Get(M.GetWorld());
    // Under the mission panel, so that nothing covers the space ahead of the ship.
    constexpr float Width = 430.f, X = 26.f, Top = 156.f;
    const bool bDone = Now.Done > 0.f;
    const FLinearColor Hue = bDone ? Mint : Cyan;
    TArray<FString> Lines;
    D.Wrap(Now.bSpoiled ? TEXT("Too hot. Wait until the gun has cooled down, then let go a little earlier.") : Lesson.Text, 18, Width - 38, Lines);
    const int32 Parts = Lesson.Parts[1].Keys ? 2 : 1;
    const float Height = 58.f + Lines.Num()*23.f + Parts*34.f + 46.f;
    D.Fade(X, Top, Width, Height, Alpha(Panel,.95f), Alpha(Panel,.88f));
    D.Box(X, Top, 3, Height, Hue);
    D.Label(FString::Printf(TEXT("LESSON   %d / %d"), int32(Now.Step) + 1, int32(EStep::Count)), X + 20, Top + 24, 16, Hue);
    D.Title(bDone ? TEXT("WELL DONE") : Lesson.Title, X + Width - 20, Top + 24, 22, bDone ? Mint : Ice, EAlign::Right);
    float Y = Top + 56;
    for (const FString& Line : Lines)
    {
        D.Label(Line, X + 20, Y, 18, Now.bSpoiled && !bDone ? Amber : Ice);
        Y += 23;
    }
    Y += 11;
    for (int32 I = 0; I < Parts; ++I, Y += 34)
    {
        const FPart& Part = Lesson.Parts[I];
        const bool bMet = Now.Parts[I] >= 1.f;
        const FLinearColor Tone = bMet ? Mint : Amber;
        D.Box(X + 20, Y - 14, 138, 28, Alpha(Tone,.16f));
        D.Box(X + 20, Y - 14, 3, 28, Tone);
        D.Title(KeyText(Part, Menu), X + 90, Y, 17, Tone, EAlign::Center, 126);
        D.Label(Part.Name, X + 170, Y, 18, bMet ? Mint : Ice, EAlign::Left, 166);
        D.Meter(X + Width - 84, Y - 4, 64, 8, 1, FMath::Min(1.f, Now.Parts[I]), Tone);
    }
    // One pip per lesson.
    const float Pip = (Width - 40)/int32(EStep::Count);
    for (int32 I = 0; I < int32(EStep::Count); ++I)
        D.Box(X + 20 + I*Pip, Top + Height - 36, Pip - 4, 4, I < int32(Now.Step) || (bDone && I == int32(Now.Step)) ? Mint :
              I == int32(Now.Step) ? Cyan : Alpha(Muted,.35f));
    D.Label((Gamepad::IsActive() ? FString() : FString(TEXT("ENTER   Skip lesson          "))) +
            (Menu ? Menu->GetKeyLabel(EFlightAction::MissionMenu) : FString(TEXT("M"))) + TEXT("   Leave"),
            X + 20, Top + Height - 15, 15, Muted);
}

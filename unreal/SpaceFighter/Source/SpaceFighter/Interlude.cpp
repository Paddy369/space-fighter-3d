// Short scenes between the chapters of the campaign, played before a mission briefing.
// They only play on the way forward, never on a retry, and SPACE skips them.
#include "MissionOneDirector.h"

#include "AIShip.h"
#include "Camera/CameraActor.h"
#include "Comms.h"
#include "FighterPawn.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "SpaceEffectActor.h"
#include "SpaceEnvironment.h"
#include "EngineUtils.h"

namespace
{
    struct FSceneShip { const TCHAR* Key; EShipFaction Side; FVector Offset; };
    struct FCameraMove { FVector From, To, LookFrom, LookTo; }; // Relative to the moving fleet.
    struct FLineShot { const TCHAR* Line; FCameraMove View; };
    struct FInterlude
    {
        int32 Mission, Sector; // The sky of another mission.
        const TCHAR* Title;
        const TCHAR* Text;
        bool bWounded; // Hulls smoke and burn.
        TArray<FSceneShip> Ships;
        TArray<FLineShot> Shots;
    };

    constexpr EShipFaction K = EShipFaction::Katuri, T = EShipFaction::Terran, S = EShipFaction::Syrrith, O = EShipFaction::Ozuun;
    constexpr float Cruise = 1500.f, Gap = 1.9f; // Seconds between two lines.

    const TArray<FInterlude>& Scenes()
    {
        static const TArray<FInterlude> All = {
            {3, 13, TEXT("EXILE"), TEXT("Three days after the fall of Sirius Prime"), true,
                {{TEXT("chrysalis"), K, {0, 0, 0}}, {TEXT("manta"), K, {-7000, 9500, 700}}, {TEXT("nautilus"), K, {5500, -9500, -500}},
                 {TEXT("sickle"), K, {13000, 3500, 500}}, {TEXT("sickle"), K, {11000, 7000, 200}}, {TEXT("nymph"), K, {-12000, -4000, 300}},
                 {TEXT("nymph"), K, {-14500, -1500, -200}}, {TEXT("nymph"), K, {-13500, 3500, 600}}, {TEXT("scarab"), K, {3000, 14500, 900}}},
                {{TEXT("M03_Exile1"), {{21000, -21000, 6500}, {15000, -23000, 5200}, {-2000, 0, 0}, {-3000, 1000, 0}}},
                 {TEXT("M03_Exile2"), {{14000, -6500, 1900}, {10500, -7600, 2200}, {1000, 0, 0}, {-500, 0, 0}}},
                 {TEXT("M03_Exile3"), {{19500, 8500, 1500}, {17500, 10000, 1700}, {11500, 5000, 300}, {11500, 5000, 300}}},
                 {TEXT("M03_Exile4"), {{24000, 1500, 2600}, {27000, 500, 3200}, {0, 0, 0}, {0, 0, 0}}}}},
            {8, 15, TEXT("INTERCEPTED SIGNAL"), TEXT("Terran command channel  ·  TFS Sovereign to TFS Meridian"), false,
                {{TEXT("bastion"), T, {0, 0, 0}}, {TEXT("haven"), T, {-9000, 15000, -600}}, {TEXT("halberd"), T, {6500, -8500, 300}},
                 {TEXT("halberd"), T, {6500, 7000, 600}}, {TEXT("corsair"), T, {14500, -2500, 800}}, {TEXT("corsair"), T, {13500, 2500, 400}},
                 {TEXT("hornet"), T, {1500, 19500, 900}}, {TEXT("hornet"), T, {-1500, 22500, 500}}},
                {{TEXT("M08_Signal1"), {{20000, -12500, 1700}, {14500, -9000, 2100}, {0, 0, 300}, {0, 0, 300}}},
                 {TEXT("M08_Signal2"), {{6000, 24500, 3200}, {1500, 26000, 2600}, {-8500, 14500, 0}, {-9000, 15000, 0}}},
                 {TEXT("M08_Signal3"), {{9500, -3500, 1000}, {16500, -9500, 2800}, {0, 0, 300}, {-2000, 4000, 0}}}}},
            {13, 12, TEXT("LEFT BEHIND"), TEXT("Two days after the fall of Apocalypse Outpost"), true,
                {{TEXT("haven"), T, {0, 0, 0}}, {TEXT("corsair"), T, {10500, -5200, 900}}, {TEXT("lancer"), T, {-6500, 10500, -400}},
                 {TEXT("halberd"), T, {-5000, -11500, 300}}, {TEXT("kestrel"), T, {-12500, 4000, 800}}, {TEXT("petrel"), T, {-10500, -4000, 100}}},
                {{TEXT("M13_Doubt1"), {{15500, -8200, 1500}, {14500, -8800, 1700}, {9500, -4600, 700}, {9500, -4600, 700}}},
                 {TEXT("M13_Doubt2"), {{13500, -11000, 2600}, {9500, -12500, 3200}, {0, 0, 0}, {0, 0, 0}}},
                 {TEXT("M13_Doubt3"), {{15000, -2800, 1400}, {15200, -3400, 1300}, {10000, -5000, 800}, {10000, -5000, 800}}},
                 {TEXT("M13_Doubt4"), {{17500, 9500, 3000}, {23500, 12500, 5500}, {0, 0, 0}, {-2000, 0, 0}}}}},
            {18, 17, TEXT("THE LAST EVENING"), TEXT("Two fleets on one heading beyond the Pale Gate"), false,
                {{TEXT("chrysalis"), K, {0, -8500, 0}}, {TEXT("haven"), T, {-1000, 8500, 0}}, {TEXT("nautilus"), K, {-12500, -14000, 600}},
                 {TEXT("manta"), K, {9500, -15500, -300}}, {TEXT("lancer"), T, {9500, 15500, -300}}, {TEXT("halberd"), T, {-12500, 15000, 500}},
                 {TEXT("sickle"), K, {12500, -1800, 700}}, {TEXT("corsair"), T, {12500, 1800, 700}}, {TEXT("sickle"), K, {17000, -5000, 300}},
                 {TEXT("corsair"), T, {17000, 5000, 300}}},
                {{TEXT("M18_Eve1"), {{16000, 21500, 4200}, {11500, 22500, 3600}, {-500, 8000, 0}, {-500, 8000, 0}}},
                 {TEXT("M18_Eve2"), {{19500, -4800, 1500}, {18500, -5800, 1600}, {12300, -800, 600}, {12300, -800, 600}}},
                 {TEXT("M18_Eve3"), {{18800, 5400, 1500}, {18000, 6200, 1700}, {12300, 800, 600}, {12300, 800, 600}}},
                 {TEXT("M18_Eve4"), {{26000, 0, 3500}, {33000, 0, 9500}, {0, 0, 0}, {-3000, 0, 0}}}}},
            {19, 19, TEXT("HOMECOMING"), TEXT("Eleven weeks after the Crown"), false,
                {{TEXT("chrysalis"), K, {0, 0, 0}}, {TEXT("manta"), K, {8500, -9500, -300}}, {TEXT("nautilus"), K, {-6500, 10000, 500}},
                 {TEXT("sickle"), K, {13500, 3500, 500}}, {TEXT("nymph"), K, {-11000, -5000, 300}}, {TEXT("nymph"), K, {-13500, 2500, 600}}},
                {{TEXT("M19_Home1"), {{20000, -18000, 5200}, {15500, -19500, 4400}, {0, 0, 0}, {-1000, 0, 0}}},
                 {TEXT("M19_Home2"), {{20500, 7500, 1600}, {18500, 9000, 1800}, {12500, 3500, 300}, {12500, 3500, 300}}},
                 {TEXT("M19_Home3"), {{16000, 12500, 3400}, {22500, 9500, 4600}, {0, 0, 0}, {-2000, 0, 0}}}}},
            {21, 20, TEXT("THE OLDER WAR"), TEXT("Two voices on an open channel"), false,
                {{TEXT("lotus"), S, {0, -15000, 0}}, {TEXT("willow"), S, {12500, -19500, 600}}, {TEXT("thistle"), S, {13500, -10500, 300}}, {TEXT("thorn"), S, {16500, -13500, 700}},
                 {TEXT("geode"), O, {0, 15000, 0}}, {TEXT("obsidian"), O, {12500, 19500, 600}}, {TEXT("beryl"), O, {13500, 10500, 300}}, {TEXT("flint"), O, {16500, 13500, 700}}},
                {{TEXT("M21_Eve1"), {{23000, -24000, 5600}, {18500, -27000, 6400}, {1500, -15000, 0}, {1500, -15000, 0}}},
                 {TEXT("M21_Eve2"), {{23000, 23500, 4600}, {18500, 26500, 5400}, {1500, 15000, 0}, {1500, 15000, 0}}},
                 {TEXT("M21_Eve3"), {{38000, 3000, 9000}, {42000, -2000, 11000}, {0, 0, 0}, {0, 0, 0}}},
                 {TEXT("M21_Eve4"), {{42000, -2000, 11000}, {48000, 0, 15000}, {0, 0, 0}, {0, 0, 0}}}}},
        };
        return All;
    }

    const FInterlude* SceneFor(int32 Mission)
    {
        return Scenes().FindByPredicate([Mission](const FInterlude& Scene){ return Scene.Mission == Mission; });
    }
}

void AMissionOneDirector::StartInterlude()
{
    const FInterlude* Scene = SceneFor(CurrentMission);
    if (!Scene || Phase != EMissionPhase::IntroCutscene) return;
    ClearAllShips();
    InterludeTime = 0.f;
    if (TActorIterator<ASpaceEnvironment> Env(GetWorld()); Env)
    {
        Env->SetSectorVisuals(Scene->Sector);
        Env->SetJumpPoint(false, FVector::ZeroVector);
    }
    if (auto* Radio = GetWorld()->GetSubsystem<UCommsSubsystem>()) Radio->Clear();
    for (int32 I = 0; I < Scene->Shots.Num(); ++I) UCommsSubsystem::Say(GetWorld(), Scene->Shots[I].Line, I ? .8f : 1.2f);
    for (const FSceneShip& Extra : Scene->Ships)
    {
        AAIShip* Ship = SpawnFleetShip(Extra.Key, Extra.Side, Extra.Offset, FRotator::ZeroRotator, true);
        InterludeFleet.Add(Ship);
        if (!Ship) continue;
        Ship->Behavior = EAIBehavior::Retreat; // Drives lit, straight ahead.
        Ship->SetActorTickEnabled(true);
        if (Scene->bWounded) Ship->CurrentHull = Ship->MaxHull * (InterludeFleet.Num() % 2 ? .3f : .55f);
    }
    CaptionTitle = Scene->Title;
    CaptionBody = Scene->Text;
    UpdateInterlude(0.f);
}

void AMissionOneDirector::UpdateInterlude(float Dt)
{
    const FInterlude* Scene = SceneFor(CurrentMission);
    if (!Scene) return EndInterlude();
    InterludeTime += Dt;
    // One shot for each spoken line.
    int32 Shot = 0;
    float Start = 0.f, Length = 0.f;
    for (; Shot < Scene->Shots.Num(); ++Shot, Start += Length)
    {
        Length = UCommsSubsystem::LengthOf(Scene->Shots[Shot].Line) + Gap + (Shot ? 0.f : .9f);
        if (InterludeTime < Start + Length) break;
    }
    if (Shot == Scene->Shots.Num()) return EndInterlude();

    const FVector Anchor(Cruise*InterludeTime, 0., 0.);
    for (int32 I = 0; I < InterludeFleet.Num(); ++I)
    {
        AAIShip* Ship = InterludeFleet[I].Get();
        if (!Ship) continue;
        const float Sway = FMath::Sin(InterludeTime*.7f + I*1.9f);
        Ship->SetActorLocationAndRotation(Anchor + Scene->Ships[I].Offset + FVector(0., 0., 90.*Sway), FRotator(0.f, 0.f, 1.4f*Sway));
    }
    const FCameraMove& View = Scene->Shots[Shot].View;
    const float A = FMath::SmoothStep(0.f, 1.f, (InterludeTime - Start)/Length);
    const FVector Eye = Anchor + FMath::Lerp(View.From, View.To, A);
    if (CutsceneCamera) CutsceneCamera->SetActorLocationAndRotation(Eye, (Anchor + FMath::Lerp(View.LookFrom, View.LookTo, A) - Eye).Rotation());
}

void AMissionOneDirector::EndInterlude()
{
    if (!IsInterlude()) return;
    InterludeTime = -1.f;
    InterludeFleet.Reset();
    StartMission(CurrentMission); // Back to the plain briefing.
}

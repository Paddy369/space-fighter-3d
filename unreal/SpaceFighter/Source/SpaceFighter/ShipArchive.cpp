// The ship archive: real hulls on a stage far above the battle, and the page around them.
#include "ShipArchive.h"

#include "BattleAudio.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "EngineUtils.h"
#include "FlightDisplay.h"
#include "GameFramework/PlayerController.h"
#include "Gamepad.h"
#include "MissionMenu.h"
#include "MissionOneDirector.h"
#include "ShipCatalog.h"
#include "SpaceEnvironment.h"

namespace
{
    using namespace ShipArchive;

    const FEntry Entries[] = {
        {TEXT("mite"), TEXT("SCOUT INTERCEPTOR"), TEXT("Boomerang seekers"), TEXT("Grown in clutches of twelve. Pilots pick theirs by the sound of its hull.")},
        {TEXT("nymph"), TEXT("COURIER"), TEXT("Unarmed"), TEXT("Carries envoys and the wounded. Every Katuri child has drawn one.")},
        {TEXT("wasp"), TEXT("RAMMER"), TEXT("Explosive ram"), TEXT("It has no guns and no way back. Only volunteers fly it.")},
        {TEXT("vesper"), TEXT("PILOT FIGHTER"), TEXT("Pulse, beam, ion bolt and rockets"), TEXT("Named after the evening star over Sirius Prime. This one is yours.")},
        {TEXT("scarab"), TEXT("LIGHT FIGHTER"), TEXT("Guided rockets"), TEXT("Two armoured lobes and a stubborn pilot. Most of the home guard flies it.")},
        {TEXT("talon"), TEXT("HEAVY STRIKER"), TEXT("Guided rockets"), TEXT("Built to crack convoys. Its gold trays glow after a long burn.")},
        {TEXT("sickle"), TEXT("HEAVY FIGHTER"), TEXT("Boomerang seekers"), TEXT("The turret disc turns on its own, so the pilot can look where the danger is.")},
        {TEXT("manta"), TEXT("BATTLESHIP"), TEXT("Plasma turrets and guided rockets"), TEXT("It glides into the line of fire and stays there. Crews call that good manners.")},
        {TEXT("nautilus"), TEXT("CRUISER"), TEXT("Plasma turrets"), TEXT("Its red drive blocks are older than most of the colonies it protects.")},
        {TEXT("calyx"), TEXT("ESCORT CARRIER"), TEXT("Plasma turrets"), TEXT("The green tanks feed the young hulls inside until they can fly.")},
        {TEXT("citadel"), TEXT("ORBITAL DEFENDER"), TEXT("Plasma turrets and guided rockets"), TEXT("The lenses on its dome have watched the same sky for two hundred years.")},
        {TEXT("chrysalis"), TEXT("FLEET CARRIER"), TEXT("Plasma turrets"), TEXT("Two halves grown in two yards and joined in orbit. No two are alike.")},
        {TEXT("starbase"), TEXT("ORBITAL STARBASE"), TEXT("Plasma turrets"), TEXT("Starbase 69. Traders, refugees and pilots meet under its caged light.")},

        {TEXT("hornet"), TEXT("ASSAULT FIGHTER"), TEXT("Boomerang seekers"), TEXT("Cheap, loud and launched by the dozen. Its seekers turn back if they miss.")},
        {TEXT("petrel"), TEXT("SHUTTLE"), TEXT("Unarmed"), TEXT("Takes officers between the ships. Flight schools on both sides use old ones as targets.")},
        {TEXT("kestrel"), TEXT("INTERCEPTOR"), TEXT("Pulse guns"), TEXT("The first fighter of every Terran cadet and the last of many.")},
        {TEXT("dart"), TEXT("LIGHT INTERCEPTOR"), TEXT("Pulse guns"), TEXT("An engine with a seat. Nothing in the United Fleet turns faster.")},
        {TEXT("corsair"), TEXT("STRIKE FIGHTER"), TEXT("Boomerang seekers"), TEXT("Lieutenant Rook flies one with violet guns. Do not wait for him to miss.")},
        {TEXT("anvil"), TEXT("HEAVY BOMBER"), TEXT("Heavy pulse guns"), TEXT("Two long guns under a slab of armour. It aims with the whole ship.")},
        {TEXT("bulwark"), TEXT("HEAVY FIGHTER"), TEXT("Guided rockets"), TEXT("The ring is armour, not a drive. Engineers still argue about it.")},
        {TEXT("twinboom"), TEXT("LASER INTERCEPTOR"), TEXT("Twin lasers, four seconds"), TEXT("It locks its course while the lasers burn. That is the time to move.")},
        {TEXT("atlas"), TEXT("TRANSPORT"), TEXT("Unarmed"), TEXT("Feeds the front. A fleet without its Atlas convoys lasts nine days.")},
        {TEXT("halberd"), TEXT("FRIGATE"), TEXT("Guided rockets"), TEXT("Keeps fighters off the large hulls. Its violet pods never sleep.")},
        {TEXT("lancer"), TEXT("DESTROYER"), TEXT("Plasma turrets"), TEXT("Long, narrow and always bow first. Its crews paint a rib for every siege.")},
        {TEXT("bastion"), TEXT("CAPITAL SHIP"), TEXT("Plasma turrets"), TEXT("The bare truss at its waist is the weak spot. Everyone aboard knows it.")},
        {TEXT("haven"), TEXT("FLEET CARRIER"), TEXT("Plasma turrets"), TEXT("The deck curves around its launch barrel. Break the bays and it is only a large target.")},
        {TEXT("outpost"), TEXT("ORBITAL OUTPOST"), TEXT("Plasma turrets and guided rockets"), TEXT("Built in six weeks to hold for six years. Four hundred people live in the ring.")},
        {TEXT("fortress"), TEXT("ORBITAL STARBASE"), TEXT("Guided rockets"), TEXT("The shield of Earth. No fleet had come within range of it before this war.")},
    };
    static_assert(UE_ARRAY_COUNT(Entries) == Count);

    const FVector Stage(0, 0, 3.e6);
    constexpr float ViewAngle = 40.f;
}

const ShipArchive::FEntry& ShipArchive::Get(int32 Index) { return Entries[Index]; }

// The camera manager and the sky rest while the game is paused.
static void RefreshView(UWorld& World, APlayerController& PC)
{
    if (PC.PlayerCameraManager) PC.PlayerCameraManager->UpdateCamera(0.f);
    for (TActorIterator<ASpaceEnvironment> It(&World); It; ++It) static_cast<AActor*>(*It)->Tick(0.f);
}

void AMissionOneDirector::ShowMenuPage(MissionMenu::EPage Page)
{
    if (Page == MenuPage) return;
    APlayerController* PC = GetWorld()->GetFirstPlayerController();
    if (!PC || !CutsceneCamera) return;
    UCameraComponent* Lens = CutsceneCamera->GetCameraComponent();
    const bool bWasArchive = MenuPage == MissionMenu::EPage::Ships;
    MenuPage = Page;
    if (Page == MissionMenu::EPage::Ships)
    {
        Archive.View = PC->GetViewTarget();
        Archive.Camera = CutsceneCamera->GetActorTransform();
        Archive.FieldOfView = Lens->FieldOfView;
        Archive.Shown = INDEX_NONE;
        if (!ArchiveShip)
        {
            ArchiveShip = GetWorld()->SpawnActor<AStaticMeshActor>(Stage, FRotator::ZeroRotator);
            ArchiveShip->SetMobility(EComponentMobility::Movable);
            ArchiveShip->SetActorEnableCollision(false);
            ArchiveShip->GetStaticMeshComponent()->bForceMipStreaming = true;
        }
        ArchiveShip->SetActorHiddenInGame(false);
        Lens->SetFieldOfView(ViewAngle);
        PC->SetViewTarget(CutsceneCamera);
        PoseArchive(0.f);
    }
    else if (bWasArchive)
    {
        if (ArchiveShip) ArchiveShip->SetActorHiddenInGame(true);
        CutsceneCamera->SetActorTransform(Archive.Camera);
        Lens->SetFieldOfView(Archive.FieldOfView);
        if (Archive.View.IsValid()) PC->SetViewTarget(Archive.View.Get());
        RefreshView(*GetWorld(), *PC);
    }
}

// Loads the chosen ship, turns it and fits it into the window.
void AMissionOneDirector::PoseArchive(float Dt)
{
    APlayerController* PC = GetWorld()->GetFirstPlayerController();
    if (!PC || !ArchiveShip || !CutsceneCamera) return;
    UStaticMeshComponent* Hull = ArchiveShip->GetStaticMeshComponent();
    if (Archive.Shown != Archive.Index)
    {
        const FShipSpec* Spec = FShipCatalog::Find(Entries[Archive.Index].Key);
        UStaticMesh* Mesh = Spec ? LoadObject<UStaticMesh>(nullptr, *Spec->MeshPath) : nullptr;
        if (!Mesh) return;
        Hull->SetStaticMesh(Mesh);
        FShipCatalog::ApplyFinishes(Hull);
        Archive.Shown = Archive.Index;
        Archive.Yaw = 215.f;
        Archive.Pitch = -20.f;
        Archive.Distance = 0.f;
        Archive.Length = Mesh->GetBoundingBox().GetSize().X/100.f;
        Archive.Mounts = 0;
        for (const FName Socket : Hull->GetAllSocketNames()) Archive.Mounts += Socket.ToString().StartsWith(TEXT("Weapon_"));
    }
    const FBox Bounds = Hull->GetStaticMesh()->GetBoundingBox();
    const float Reach = Bounds.GetExtent().Size2D()*.92f;
    Archive.Yaw = FRotator::ClampAxis(Archive.Yaw + 11.f*Dt);
    if (Archive.Distance <= 0.f) Archive.Distance = Reach/.17f;

    const FRotator Turn(0, Archive.Yaw, 0), Look(Archive.Pitch, 0, 0);
    ArchiveShip->SetActorLocationAndRotation(Stage - Turn.RotateVector(Bounds.GetCenter()), Turn);
    CutsceneCamera->SetActorLocationAndRotation(Stage - Look.Vector()*Archive.Distance, Look);
    RefreshView(*GetWorld(), *PC);

    // Measure the picture instead of guessing how the screen shape changes the view.
    int32 Width, Height;
    PC->GetViewportSize(Width, Height);
    const float Scale = FMath::Min(Width/1600.f, Height/900.f);
    FVector2D A, B;
    if (Scale <= 0.f || !PC->ProjectWorldLocationToScreen(Stage, A) || !PC->ProjectWorldLocationToScreen(Stage + FVector(0, Reach, 0), B)) return;
    const float Shown = FVector2D::Distance(A, B)/Scale, Wanted = Window.GetSize().X*.46f;
    if (Shown < 1.f) return;
    Archive.PixelsPerMetre = Shown/(Reach/100.f);
    Archive.Distance *= Shown/Wanted;
}

// Handles the archive while it is open. False for a click that belongs to the buttons above it.
bool AMissionOneDirector::UpdateArchive(APlayerController& PC)
{
    auto Pressed = [&PC](FKey Key) { return Gamepad::Pressed(PC, Key); };
    if (Pressed(EKeys::Escape) || Pressed(EKeys::RightMouseButton))
    {
        ShowMenuPage(MissionMenu::EPage::Map);
        UBattleAudio::PlayLocal(GetWorld(), TEXT("UIBack"), .34f);
        return true;
    }
    const bool bClick = Pressed(EKeys::LeftMouseButton);
    const int32 Before = Archive.Index;
    const int32 Move = int32(Pressed(EKeys::Down) || Pressed(EKeys::MouseScrollDown)) - int32(Pressed(EKeys::Up) || Pressed(EKeys::MouseScrollUp));
    Archive.Index = (Archive.Index + Move + Count) % Count;
    for (int32 I = 0; bClick && I < Count; ++I) if (Row(I).IsInside(MenuCursor)) Archive.Index = I;
    if (Archive.Index != Before) UBattleAudio::PlayLocal(GetWorld(), TEXT("UIMove"), .30f);

    const float Dt = FMath::Min(FApp::GetDeltaTime(), .05);
    auto Held = [&PC](FKey Key, FKey Pad) { return float(PC.IsInputKeyDown(Key) || PC.IsInputKeyDown(Pad)); };
    FVector2D Turn = Gamepad::Stick(PC, true)*130.f*Dt;
    Turn.X += (Held(EKeys::Right, EKeys::Gamepad_DPad_Right) - Held(EKeys::Left, EKeys::Gamepad_DPad_Left))*110.f*Dt;
    if (bClick) bTurningShip = Window.IsInside(MenuCursor);
    bTurningShip &= PC.IsInputKeyDown(EKeys::LeftMouseButton);
    if (bTurningShip && !bClick) Turn += (MenuCursor - Archive.Drag)*FVector2D(.4, -.25);
    Archive.Drag = MenuCursor;
    Archive.Yaw -= Turn.X;
    Archive.Pitch = FMath::Clamp(Archive.Pitch + Turn.Y, -85.f, 70.f);
    PoseArchive(bTurningShip || !Turn.IsNearlyZero() ? 0.f : Dt);
    return !bClick || MenuCursor.Y > MissionMenu::Tab(0).Max.Y;
}

void AMissionOneDirector::DrawArchive(FlightDisplay::FDisplay& D, FVector2D Centre, FVector2D Mouse) const
{
    using namespace FlightDisplay;
    const float X = Centre.X, Y = Centre.Y;
    auto Plate = [&](float Left, float Top, float Right, float Bottom) { D.Box(X+Left, Y+Top, Right-Left, Bottom-Top, Alpha(Panel,.95f)); };
    Plate(-764, -350, -428, 388);
    Plate(398, -350, 764, 388);
    Plate(-764, 388, 764, 428);
    for (const float Side : {-428.f, 397.f}) D.Box(X+Side, Y-350, 1, 738, Alpha(Cyan,.35f));

    D.Label(TEXT("KATURI EMPIRE"), X-740, Y-328, 14, Cyan);
    D.Label(TEXT("TERRAN UNITED FLEET"), X-740, Y+Row(Katuri).Min.Y-12, 14, Coral);
    for (int32 I = 0; I < Count; ++I)
    {
        const FShipSpec* Spec = FShipCatalog::Find(Entries[I].Key);
        if (!Spec) continue;
        const FBox2D Box = Row(I);
        const float Left = X+Box.Min.X, Top = Y+Box.Min.Y, Mid = Y+Box.GetCenter().Y, Width = Box.GetSize().X;
        const bool bActive = I == Archive.Index, bHot = Box.IsInside(Mouse);
        FString Name = Spec->DisplayName;
        if (!Name.RemoveFromStart(TEXT("Katuri "))) Name.RemoveFromStart(TEXT("Terran "));
        D.Fade(Left, Top, Width, Box.GetSize().Y, Alpha(bActive ? Cyan : Track, bActive ? .24f : bHot ? .9f : .45f), Alpha(Cyan, bActive ? .08f : .012f));
        if (bActive) D.Box(Left, Top, 4, Box.GetSize().Y, Cyan);
        D.Title(Name.ToUpper(), Left+16, Mid, 15, bActive || bHot ? Ice : Muted, EAlign::Left, 138);
        D.Label(Entries[I].Class, Left+Width-10, Mid, 12, bActive ? Cyan : Muted, EAlign::Right, 126);
    }

    const FEntry& Entry = Entries[Archive.Index];
    const FShipSpec* Spec = FShipCatalog::Find(Entry.Key);
    if (!Spec) return;
    const bool bKaturi = Spec->Faction == EShipFaction::Katuri;
    const float L = X+418, Wide = 322;
    FString Name = Spec->DisplayName;
    if (!Name.RemoveFromStart(TEXT("Katuri "))) Name.RemoveFromStart(TEXT("Terran "));
    D.Label(bKaturi ? TEXT("KATURI EMPIRE") : TEXT("TERRAN UNITED FLEET"), L, Y-326, 16, bKaturi ? Cyan : Coral);
    D.Title(Name.ToUpper(), L-2, Y-292, 32, Ice, EAlign::Left, Wide);
    D.Label(Entry.Class, L, Y-260, 18, Amber);
    D.Label(FString::Printf(TEXT("%.0f m"), Archive.Length), L+Wide, Y-260, 18, Ice, EAlign::Right);

    // Each bar compares the ship with the best of both fleets. The root keeps small ships readable.
    float Line = Y-214;
    auto Stat = [&](const TCHAR* Label, float FShipSpec::* Field, const TCHAR* Unit, float Factor, FLinearColor Hue)
    {
        float Best = 1.f;
        for (const FShipSpec& Each : FShipCatalog::GetAll()) Best = FMath::Max(Best, Each.*Field);
        const float Value = Spec->*Field;
        D.Label(Label, L, Line, 16, Muted);
        D.Meter(L+92, Line-5, 132, 10, 12, FMath::Sqrt(FMath::Max(0.f, Value)/Best), Hue);
        D.Label(Value > 0.f ? FString::Printf(TEXT("%.0f%s"), Value*Factor, Unit) : FString(TEXT("—")), L+Wide, Line, 17, Ice, EAlign::Right);
        Line += 31;
    };
    Stat(TEXT("HULL"), &FShipSpec::MaxHull, TEXT(""), 1.f, Mint);
    Stat(TEXT("SHIELD"), &FShipSpec::MaxShield, TEXT(""), 1.f, Cyan);
    Stat(TEXT("SPEED"), &FShipSpec::MaxSpeed, TEXT(" m/s"), .01f, Amber);
    Stat(TEXT("TURN"), &FShipSpec::TurnRateDeg, TEXT(" °/s"), 1.f, Amber);
    const bool bArmed = Spec->WeaponDamage > 0.f;
    if (bArmed)
    {
        Stat(TEXT("DAMAGE"), &FShipSpec::WeaponDamage, TEXT(""), 1.f, Coral);
        Stat(TEXT("RANGE"), &FShipSpec::WeaponRange, TEXT(" m"), .01f, Coral);
    }
    else if (Spec->bIsRammer) Stat(TEXT("IMPACT"), &FShipSpec::ContactDamage, TEXT(""), 1.f, Coral);

    TArray<FString> Lines;
    auto Section = [&](const TCHAR* Label, const FString& Text, FLinearColor Hue)
    {
        Line += 12;
        D.Label(Label, L, Line, 15, Amber);
        D.Wrap(Text, 19, Wide, Lines);
        for (const FString& Each : Lines) D.Label(Each, L, Line += 24, 19, Hue, EAlign::Left, Wide);
        Line += 24;
    };
    FString Weapon = Entry.Weapon;
    if (bArmed && Archive.Mounts > 1) Weapon += FString::Printf(TEXT(", %d mounts"), Archive.Mounts);
    Section(TEXT("WEAPONS"), Weapon, Ice);
    if (Spec->Carrier.Reserve > 0)
    {
        auto Called = [](FName Key) { return FShipCatalog::Find(Key)->DisplayName.RightChop(7); };
        const FCarrierSpec& Bay = Spec->Carrier;
        FString Wing = Called(Bay.Light);
        if (Bay.Medium != Bay.Light) Wing += TEXT(", ") + Called(Bay.Medium);
        if (Bay.Heavy != Bay.Medium) Wing += TEXT(", ") + Called(Bay.Heavy);
        Section(TEXT("HANGAR"), FString::Printf(TEXT("%d ships: %s"), Bay.Reserve, *Wing), Ice);
    }
    Section(TEXT("FROM THE ARCHIVE"), Entry.Story, Alpha(Ice,.8f));

    // The length of the pilot's own ship, at the same distance.
    constexpr float Vesper = 16.f;
    const float Bar = Archive.PixelsPerMetre*Vesper, Mid = X+Window.GetCenter().X, Low = Y+356;
    if (Bar > 2.f && Bar < 760.f)
    {
        D.Line({Mid-Bar*.5f,Low}, {Mid+Bar*.5f,Low}, Ice, 2);
        for (const float Side : {-.5f,.5f}) D.Line({Mid+Bar*Side,Low-6}, {Mid+Bar*Side,Low+6}, Ice, 2);
        D.Label(TEXT("VESPER   16 m"), Mid, Low-18, 15, Ice, EAlign::Center);
    }
    D.Label(Gamepad::IsActive() ? TEXT("D-PAD   Browse        R-STICK   Turn the ship        LB / RB   Page") :
            TEXT("UP / DOWN   Browse        LEFT / RIGHT or DRAG   Turn the ship        TAB   Page"), X-740, Y+406, 16, Muted);
    D.Label(FString::Printf(TEXT("%d / %d"), Archive.Index+1, Count), X+740, Y+406, 16, Muted, EAlign::Right);
}

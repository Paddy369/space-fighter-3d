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

        {TEXT("thorn"), TEXT("SCOUT INTERCEPTOR"), TEXT("Pulse guns"), TEXT("The first blade a garden grows. It is sent out to see who is near.")},
        {TEXT("thistle"), TEXT("LIGHT FIGHTER"), TEXT("Boomerang seekers"), TEXT("Two blades that never touch. What is caught between them stays there.")},
        {TEXT("foxglove"), TEXT("TORPEDO BOMBER"), TEXT("Guided rockets"), TEXT("Its torpedoes ripen in flight. Crews say they can smell the ripe ones.")},
        {TEXT("briar"), TEXT("HEAVY LANCER"), TEXT("Twin lasers, four seconds"), TEXT("It holds still to burn. That is the only time a Briar can be caught.")},
        {TEXT("samara"), TEXT("TRANSPORT"), TEXT("Unarmed"), TEXT("Carries seeds of new ships. The Conclave forgives the loss of a crew sooner than of a seed.")},
        {TEXT("willow"), TEXT("FRIGATE"), TEXT("Guided rockets"), TEXT("Its long fronds taste the dust for drives. It knew you were coming.")},
        {TEXT("yew"), TEXT("DESTROYER"), TEXT("Plasma turrets"), TEXT("Yews are grown for one war and rest for a century after it. This one is awake.")},
        {TEXT("hemlock"), TEXT("BATTLESHIP"), TEXT("Plasma turrets"), TEXT("Three hearts burn in its spine. It fights on with one.")},
        {TEXT("lotus"), TEXT("FLEET CARRIER"), TEXT("Plasma turrets"), TEXT("It opens only for battle. The Syrrith think of its launch as a blossom.")},
        {TEXT("banyan"), TEXT("ORBITAL STARBASE"), TEXT("Plasma turrets"), TEXT("Older than the Katuri script. Its roots have held four different moons.")},

        {TEXT("flint"), TEXT("SCOUT INTERCEPTOR"), TEXT("Pulse guns"), TEXT("Two halves of one chip. Nobody has found out what keeps them together.")},
        {TEXT("beryl"), TEXT("LIGHT FIGHTER"), TEXT("Boomerang seekers"), TEXT("Cut so exactly that every Beryl weighs the same to the last grain.")},
        {TEXT("jasper"), TEXT("TORPEDO BOMBER"), TEXT("Guided rockets"), TEXT("Every band in its stone is a year of waiting. The oldest has nine thousand.")},
        {TEXT("garnet"), TEXT("HEAVY LANCER"), TEXT("Twin lasers, four seconds"), TEXT("Its prongs hum before they fire. Pilots who hear it should already be turning.")},
        {TEXT("galena"), TEXT("TRANSPORT"), TEXT("Unarmed"), TEXT("Blocks that stack themselves. What they carry has never been seen.")},
        {TEXT("obsidian"), TEXT("FRIGATE"), TEXT("Guided rockets"), TEXT("A blade struck from a larger stone. The stone is said to be looking for it.")},
        {TEXT("basalt"), TEXT("DESTROYER"), TEXT("Plasma turrets"), TEXT("Its columns sound like an organ when it turns. Every ship nearby can feel the note.")},
        {TEXT("onyx"), TEXT("BATTLESHIP"), TEXT("Plasma turrets"), TEXT("The four corners fly on their own. Break them off and the diamond keeps its course.")},
        {TEXT("geode"), TEXT("FLEET CARRIER"), TEXT("Plasma turrets"), TEXT("Plain rock on the outside. The light inside is the only warm thing the Ozuun own.")},
        {TEXT("monolith"), TEXT("ORBITAL STARBASE"), TEXT("Plasma turrets"), TEXT("It was here before the stars around it had names. It has now decided to move.")},

        {TEXT("glint"), TEXT("SCOUT INTERCEPTOR"), TEXT("Pulse guns"), TEXT("Fast enough to outrun its own light in a mirror, or so its pilots claim.")},
        {TEXT("shard"), TEXT("LIGHT FIGHTER"), TEXT("Pulse guns"), TEXT("Its wing blades are not attached. The Dominion considers bolts an insult.")},
        {TEXT("lumen"), TEXT("COURIER"), TEXT("Unarmed"), TEXT("It carries one crystal and one order. Nobody has ever intercepted both.")},
        {TEXT("halo"), TEXT("STRIKE FIGHTER"), TEXT("Boomerang seekers"), TEXT("The ring turns with the fight. Duelists have theirs engraved with every win.")},
        {TEXT("scepter"), TEXT("LANCE BOMBER"), TEXT("Guided rockets"), TEXT("A throne room weapon that was given engines. It still expects you to kneel.")},
        {TEXT("eclipse"), TEXT("HEAVY FIGHTER"), TEXT("Boomerang seekers"), TEXT("Attacks out of the sun whenever there is one. The dark disc drinks the glare.")},
        {TEXT("obelisk"), TEXT("FRIGATE"), TEXT("Guided rockets"), TEXT("Each one is a monument first. The names on it belong to ships it has sunk.")},
        {TEXT("corona"), TEXT("CRUISER"), TEXT("Plasma turrets"), TEXT("Its blades open at dawn on a world that no longer has one.")},
        {TEXT("zenith"), TEXT("BATTLESHIP"), TEXT("Plasma turrets"), TEXT("Nine steps for nine conquered suns. There is room for a tenth.")},
        {TEXT("solstice"), TEXT("FLEET CARRIER"), TEXT("Plasma turrets"), TEXT("Raids begin on the longest night of the year. It decides which night that is.")},
        {TEXT("helios"), TEXT("ORBITAL STARBASE"), TEXT("Plasma turrets"), TEXT("A palace, a fortress and a small artificial sun. Visitors are asked to squint.")},
    };
    static_assert(UE_ARRAY_COUNT(Entries) == ShipCount);

    const TCHAR* const SideNames[] = {TEXT("KATURI EMPIRE"), TEXT("TERRAN UNITED FLEET"), TEXT("SYRRITH CONCLAVE"), TEXT("OZUUN SYNOD"), TEXT("AUREAN DOMINION")};
    FString ShortName(const FShipSpec& Spec)
    {
        FString Name = Spec.DisplayName;
        Name.RemoveFromStart(FString(Factions::Name(Spec.Faction)) + TEXT(" "));
        return Name;
    }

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
    Archive.Index = (Archive.Index + Move + ShipCount) % ShipCount;
    for (int32 I = 0; bClick && I < ShipCount; ++I) if (SideOf(I) == SideOf(Before) && Row(I).IsInside(MenuCursor)) Archive.Index = I;
    for (int32 I = 0; bClick && I < Factions::Count; ++I) if (Side(I).IsInside(MenuCursor)) Archive.Index = FirstShip[I];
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

    const int32 Open = SideOf(Archive.Index);
    for (int32 I = 0; I < Factions::Count; ++I)
    {
        const FBox2D Box = Side(I);
        const FLinearColor Hue = FShipCatalog::FactionBolt(Factions::All[I]);
        const bool bHot = Box.IsInside(Mouse);
        D.Box(X+Box.Min.X, Y+Box.Min.Y, Box.GetSize().X, Box.GetSize().Y, Alpha(I == Open ? Hue : Track, I == Open ? .26f : bHot ? .9f : .45f));
        D.Box(X+Box.Min.X, Y+Box.Max.Y-2, Box.GetSize().X, 2, Alpha(Hue, I == Open ? 1.f : .35f));
        D.Title(FString(Factions::Name(Factions::All[I])).ToUpper(), X+Box.GetCenter().X, Y+Box.GetCenter().Y, 16, I == Open || bHot ? Ice : Muted, EAlign::Center);
    }
    D.Label(SideNames[Open], X-740, Y-246, 14, FShipCatalog::FactionBolt(Factions::All[Open]));
    for (int32 I = FirstShip[Open]; I < FirstShip[Open+1]; ++I)
    {
        const FShipSpec* Spec = FShipCatalog::Find(Entries[I].Key);
        if (!Spec) continue;
        const FBox2D Box = Row(I);
        const float Left = X+Box.Min.X, Top = Y+Box.Min.Y, Mid = Y+Box.GetCenter().Y, Width = Box.GetSize().X;
        const bool bActive = I == Archive.Index, bHot = Box.IsInside(Mouse);
        D.Fade(Left, Top, Width, Box.GetSize().Y, Alpha(bActive ? Cyan : Track, bActive ? .24f : bHot ? .9f : .45f), Alpha(Cyan, bActive ? .08f : .012f));
        if (bActive) D.Box(Left, Top, 4, Box.GetSize().Y, Cyan);
        D.Title(ShortName(*Spec).ToUpper(), Left+16, Mid, 16, bActive || bHot ? Ice : Muted, EAlign::Left, 138);
        D.Label(Entries[I].Class, Left+Width-10, Mid, 12, bActive ? Cyan : Muted, EAlign::Right, 126);
    }

    const FEntry& Entry = Entries[Archive.Index];
    const FShipSpec* Spec = FShipCatalog::Find(Entry.Key);
    if (!Spec) return;
    const float L = X+418, Wide = 322;
    D.Label(SideNames[Open], L, Y-326, 16, FShipCatalog::FactionBolt(Spec->Faction));
    D.Title(ShortName(*Spec).ToUpper(), L-2, Y-292, 32, Ice, EAlign::Left, Wide);
    D.Label(Entry.Class, L, Y-260, 18, Amber);
    D.Label(FString::Printf(TEXT("%.0f m"), Archive.Length), L+Wide, Y-260, 18, Ice, EAlign::Right);

    // Each bar compares the ship with the best of all fleets. The root keeps small ships readable.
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
        auto Called = [](FName Key) { return ShortName(*FShipCatalog::Find(Key)); };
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
    D.Label(FString::Printf(TEXT("%d / %d"), Archive.Index+1, ShipCount), X+740, Y+406, 16, Muted, EAlign::Right);
}

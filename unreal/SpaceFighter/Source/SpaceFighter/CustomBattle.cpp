// Custom battle: its setup in the mission chooser and the waves it turns into.
#include "CustomBattle.h"

#include "AIShip.h"
#include "BattleAudio.h"
#include "FighterPawn.h"
#include "GameConfig.h"
#include "GameFramework/PlayerController.h"
#include "GameMenu.h"
#include "Gamepad.h"
#include "Kismet/GameplayStatics.h"
#include "MissionMenu.h"
#include "MissionOneDirector.h"
#include "SafeSave.h"

using CustomBattle::ERow;

namespace
{
    struct FFleet { const TCHAR* Name; int32 Ships; };
    const FFleet Fleets[] = {{TEXT("ALONE"), 0}, {TEXT("WING"), 4}, {TEXT("SQUADRON"), 8}, {TEXT("BATTLE GROUP"), 14}, {TEXT("ARMADA"), 24}};
    // The first ships of this list join, so that a larger fleet also has larger hulls.
    const TCHAR* const Line[] = {
        TEXT("sickle"), TEXT("nautilus"), TEXT("scarab"), TEXT("talon"), TEXT("manta"), TEXT("sickle"), TEXT("scarab"), TEXT("mite"),
        TEXT("calyx"), TEXT("nautilus"), TEXT("talon"), TEXT("sickle"), TEXT("scarab"), TEXT("mite"), TEXT("chrysalis"), TEXT("manta"),
        TEXT("nautilus"), TEXT("sickle"), TEXT("talon"), TEXT("scarab"), TEXT("manta"), TEXT("mite"), TEXT("talon"), TEXT("sickle"),
    };
    struct FForce { const TCHAR* Name; int32 Budget; };
    const FForce Forces[] = {{TEXT("PATROL"), 11}, {TEXT("SQUADRON"), 26}, {TEXT("BATTLE GROUP"), 52}, {TEXT("ARMADA"), 100}};
    // Ships to buy, and one that leads every wave.
    // Ships to buy, and what leads the waves.
    enum class ELeader { None, Carrier, Station };
    struct FMix { const TCHAR* Name; const TCHAR* Help; int32 Kinds; ELeader Leader; };
    const FMix Mixes[] = {
        {TEXT("BALANCED"), TEXT("A bit of everything they fly."), WaveShips::Any, ELeader::None},
        {TEXT("FIGHTERS"), TEXT("Fast and fragile, and many of them. Keep moving."), WaveShips::Fighter, ELeader::None},
        {TEXT("BOMBERS"), TEXT("Rockets, heavy guns and twin lasers. Shoot the rockets down or dive below them."), WaveShips::Bomber, ELeader::None},
        {TEXT("BATTLE LINE"), TEXT("Large warships with a thin screen. Break their batteries and drives."), WaveShips::Line | WaveShips::Screen, ELeader::None},
        {TEXT("CARRIERS"), TEXT("A carrier leads every wave. Its bays keep launching until you break them."), WaveShips::Fighter | WaveShips::Screen, ELeader::Carrier},
        {TEXT("STRONGHOLD"), TEXT("The first wave holds an orbital station. Bring ships that can take a beating."), WaveShips::Any, ELeader::Station},
    };
    struct FEnemy { const TCHAR* Name; const TCHAR* Help; TArray<EShipFaction> Sides; };
    const FEnemy Enemies[] = {
        {TEXT("TERRAN UNITED FLEET"), TEXT("Steel, discipline and numbers."), {EShipFaction::Terran}},
        {TEXT("SYRRITH CONCLAVE"), TEXT("Quick green blades with strong shields and thin hulls. Ion bolts help."), {EShipFaction::Syrrith}},
        {TEXT("OZUUN SYNOD"), TEXT("Slow violet stone. Weak shields, very tough hulls and heavy rounds."), {EShipFaction::Ozuun}},
        {TEXT("AUREAN DOMINION"), TEXT("Gold raiders with strong shields over light hulls. They come fast and together."), {EShipFaction::Aurean}},
        {TEXT("ALL OF THEM"), TEXT("Four fleets that also fight each other. Let them, then finish what is left."), {EShipFaction::Terran, EShipFaction::Syrrith, EShipFaction::Ozuun, EShipFaction::Aurean}},
    };
    const int32 WaveCounts[] = {1, 2, 3, 5};

    int32 Choices(ERow Row)
    {
        switch (Row)
        {
        case ERow::Sector: return MissionMenu::Count;
        case ERow::Fleet: return UE_ARRAY_COUNT(Fleets);
        case ERow::Force: return UE_ARRAY_COUNT(Forces);
        case ERow::Enemy: return UE_ARRAY_COUNT(Enemies);
        case ERow::Mix: return UE_ARRAY_COUNT(Mixes);
        case ERow::Waves: return UE_ARRAY_COUNT(WaveCounts);
        default: return 2;
        }
    }
}

const TCHAR* CustomBattle::RowName(int32 Index)
{
    static const TCHAR* Names[] = {TEXT("SECTOR"), TEXT("YOUR FLEET"), TEXT("ENEMY"), TEXT("ENEMY FORCE"), TEXT("ENEMY SHIPS"), TEXT("WAVES"), TEXT("LIEUTENANT ROOK"), TEXT("DIFFICULTY")};
    static_assert(UE_ARRAY_COUNT(Names) == Rows);
    return Names[Index];
}

const TCHAR* CustomBattle::RowHelp(int32 Index, int32 Value)
{
    switch (static_cast<ERow>(Index))
    {
    case ERow::Sector: return TEXT("Mines and ion storms come with their sector. You can also pick it on the map.");
    case ERow::Fleet: return TEXT("Ships that fight beside you from the start. They follow your wing orders.");
    case ERow::Enemy: return Enemies[Value].Help;
    case ERow::Force: return TEXT("The size of the first wave. Each later wave is a fifth larger.");
    case ERow::Mix: return Mixes[Value].Help;
    case ERow::Waves: return TEXT("Destroy them all to win. Your hull is repaired a little between two waves.");
    case ERow::Rook: return TEXT("The Terran ace joins the last wave and hunts only you.");
    default: return TEXT("The same setting as in the campaign and the options.");
    }
}

FString CustomBattle::ValueText(int32 Index, int32 Value)
{
    switch (static_cast<ERow>(Index))
    {
    case ERow::Sector: return MissionMenu::Missions[Value].Sector;
    case ERow::Fleet: return Fleets[Value].Ships ? FString::Printf(TEXT("%s   %d"), Fleets[Value].Name, Fleets[Value].Ships) : FString(Fleets[Value].Name);
    case ERow::Enemy: return Enemies[Value].Name;
    case ERow::Force: return Forces[Value].Name;
    case ERow::Mix: return Mixes[Value].Name;
    case ERow::Waves: return FString::FromInt(WaveCounts[Value]);
    case ERow::Rook: return Value ? TEXT("JOINS THE BATTLE") : TEXT("STAYS AWAY");
    default: return FSpaceGameConfig::DifficultyName(FSpaceGameConfig::GetSelectedDifficulty());
    }
}

void UCustomBattleSetup::Step(ERow Row, int32 By)
{
    Repair();
    int32& Value = Values[int32(Row)];
    const int32 Was = Value, Number = Choices(Row);
    do Value = (Value + By + Number) % Number; // Two missions in one sector count once.
    while (Row == ERow::Sector && FCString::Strcmp(MissionMenu::Missions[Value].Sector, MissionMenu::Missions[Was].Sector) == 0 && Value != Was);
}

void UCustomBattleSetup::Repair()
{
    Values.SetNumZeroed(int32(ERow::Difficulty));
    for (int32 I = 0; I < Values.Num(); ++I) Values[I] = FMath::Clamp(Values[I], 0, Choices(static_cast<ERow>(I)) - 1);
}

UCustomBattleSetup* AMissionOneDirector::LoadBattle()
{
    if (Battle) return Battle;
    const FString Slot = FleetSlotPrefix + TEXT("Battle");
    if (SafeSave::Exists(Slot)) Battle = SafeSave::Read<UCustomBattleSetup>(Slot);
    if (!Battle) Battle = NewObject<UCustomBattleSetup>(this);
    Battle->Repair();
    return Battle;
}

// Handles the setup while it is open or clicked. True when the input is used up.
bool AMissionOneDirector::UpdateBattleSetup(APlayerController& PC)
{
    using namespace MissionMenu;
    auto Pressed = [&PC](FKey Key) { return Gamepad::Pressed(PC, Key); };
    const bool bClick = Pressed(EKeys::LeftMouseButton);
    UCustomBattleSetup& Setup = *LoadBattle();
    auto Change = [&](int32 Row, int32 By)
    {
        if (Row < Setup.Values.Num()) Setup.Step(static_cast<ERow>(Row), By);
        else if (auto* Menu = USpaceMenuSubsystem::Get(GetWorld())) Menu->CycleDifficulty(By);
        UBattleAudio::PlayLocal(GetWorld(), TEXT("UITick"), .34f);
    };
    for (int32 Row = 0; bClick && Row < CustomBattle::Rows; ++Row)
    {
        const FBox2D Box = CustomBattle::RowBox(Row);
        if (!Box.IsInside(MenuCursor)) continue;
        bBattleSetup = true;
        BattleRow = Row;
        if (MenuCursor.X >= CustomBattle::ValueLeft) Change(Row, MenuCursor.X < (CustomBattle::ValueLeft + Box.Max.X)*.5 ? -1 : 1);
        return true;
    }
    for (int32 I = 1; bClick && I <= Count; ++I)
    {
        if (FVector2D::Distance(Node(I), MenuCursor) >= NodeRadius) continue;
        bBattleSetup = true;
        BattleRow = int32(ERow::Sector);
        Setup.Values[BattleRow] = I - 1;
        UBattleAudio::PlayLocal(GetWorld(), TEXT("UITick"), .34f);
        return true;
    }
    const bool bGo = Pressed(EKeys::Enter) || (bClick && Launch.IsInside(MenuCursor));
    if (!bBattleSetup)
    {
        bBattleSetup = bGo;
        if (bGo) UBattleAudio::PlayLocal(GetWorld(), TEXT("UIConfirm"), .34f);
        return bGo;
    }
    if (bGo)
    {
        if ((!bSelfReviewMode || ReviewSuite == TEXT("flight")) && !SafeSave::Write(Battle, FleetSlotPrefix + TEXT("Battle")))
            UE_LOG(LogTemp, Warning, TEXT("Could not save the custom battle."));
        CloseMissionMenu(true);
        return true;
    }
    if (Pressed(EKeys::Escape) || Pressed(EKeys::RightMouseButton))
    {
        bBattleSetup = false;
        UBattleAudio::PlayLocal(GetWorld(), TEXT("UIBack"), .34f);
        return true;
    }
    const int32 Move = int32(Pressed(EKeys::Down) || Pressed(EKeys::MouseScrollDown)) - int32(Pressed(EKeys::Up) || Pressed(EKeys::MouseScrollUp));
    if (Move)
    {
        BattleRow = (BattleRow + Move + CustomBattle::Rows) % CustomBattle::Rows;
        UBattleAudio::PlayLocal(GetWorld(), TEXT("UIMove"), .30f);
    }
    const int32 Turn = int32(Pressed(EKeys::Right)) - int32(Pressed(EKeys::Left));
    if (Turn) Change(BattleRow, Turn);
    if (bClick && MissionMenu::Difficulty.IsInside(MenuCursor)) Change(CustomBattle::Rows - 1, MenuCursor.X < MissionMenu::Difficulty.GetCenter().X ? -1 : 1);
    // A click on the list, a button or the mission key leaves the setup.
    return Move || Turn || !bClick;
}

int32 AMissionOneDirector::GetBattleSector() const
{
    return Battle ? Battle->Get(ERow::Sector) + 1 : 1;
}

void AMissionOneDirector::SetupBattle()
{
    EndlessWave = 0;
    const int32 Ships = Fleets[LoadBattle()->Get(ERow::Fleet)].Ships;
    static_assert(UE_ARRAY_COUNT(Line) == 24);
    WarpGroup(EShipFaction::Katuri, TArray<const TCHAR*>(Line, Ships), BaseLocation + FVector(9000, 0, 0), BaseLocation + FVector(60000, 0, 0));
    AddGoal("wave", FString(), false);
    StartBattleWave();
}

void AMissionOneDirector::StartBattleWave()
{
    const int32 Wave = ++EndlessWave, Waves = WaveCounts[Battle->Get(ERow::Waves)];
    const FMix& Mix = Mixes[Battle->Get(ERow::Mix)];
    const int32 Budget = FMath::RoundToInt(Forces[Battle->Get(ERow::Force)].Budget*(1.f + .2f*(Wave - 1)));
    const TArray<EShipFaction>& Sides = Enemies[Battle->Get(ERow::Enemy)].Sides;
    FVector Centre = FVector::ZeroVector;
    for (int32 I = 0; I < Sides.Num(); ++I)
    {
        const EShipFaction Side = Sides[I];
        const int32 Share = FMath::Max(4, Budget/Sides.Num());
        TArray<const TCHAR*> Ships;
        if (Mix.Leader == ELeader::Carrier)
            for (int32 N = 0; N < FMath::Clamp(Share/45, 1, 3); ++N) Ships.Add(WaveShips::Carrier(Side));
        BuyShips(Side, Share, MAX_int32, Mix.Kinds, Ships);
        Centre = SpawnWave(Side, Ships, 1 + Ships.Num()/12);
        if (Mix.Leader != ELeader::Station || Wave > 1) continue;
        const TCHAR* Key = Side == EShipFaction::Syrrith ? TEXT("banyan") : Side == EShipFaction::Ozuun ? TEXT("monolith") : Side == EShipFaction::Aurean ? TEXT("helios") : TEXT("outpost");
        const FVector Way = FVector(46000, 0, 0).RotateAngleAxis(360.*I/Sides.Num(), FVector::UpVector);
        StationGroupLabel = TEXT("ENEMY STATION");
        if (AAIShip* Station = SpawnFleetShip(Key, Side, Centre + Way, (-Way).Rotation(), false, false)) ObjectiveStations.Add(Station);
    }
    if (Battle->Get(ERow::Rook) && Wave == Waves &&
        SpawnAce(Centre + FVector(0, -46000, 0), 620.f, 320.f, true)) Story(TEXT("Ace"), .6f);

    EndlessShips = GetAliveHostilesCount();
    EndlessBreak = 0.f;
    FMissionGoal& Goal = *FindGoal("wave");
    Goal.Text = Waves > 1 ? FString::Printf(TEXT("Destroy wave %d of %d"), Wave, Waves) : FString(TEXT("Destroy the enemy force"));
    Goal.Count = 0;
    Goal.Needed = EndlessShips;
    Announce(Waves > 1 ? FString::Printf(TEXT("WAVE %d OF %d"), Wave, Waves) : FString(TEXT("ENEMY FORCE IN SIGHT")),
             FString::Printf(TEXT("%d enemy ships against your fleet of %d."), EndlessShips, GetAliveAlliesCount() + 1),
             FString::Printf(TEXT("%s  /  Destroy every enemy ship"), MissionMenu::Missions[GetBattleSector() - 1].Sector));
    UE_LOG(LogTemp, Display, TEXT("Custom battle wave %d of %d with %d ships, fleet %d, sector %d"), Wave, Waves, EndlessShips, GetAliveAlliesCount(), GetBattleSector());
}

void AMissionOneDirector::UpdateBattle(float Dt)
{
    if (EndlessBreak > 0.f)
    {
        if ((EndlessBreak -= Dt) <= 0.f) StartBattleWave();
        return;
    }
    if (!CountWave()) return;
    Score += 500*EndlessWave;
    if (EndlessWave >= WaveCounts[Battle->Get(ERow::Waves)])
    {
        ResolveGoal("wave", true);
        return EnterEndPhase(EMissionPhase::Victory, TEXT("BATTLE WON"), TEXT("Every enemy ship is down. Change the setup in the mission list for another fight."));
    }
    EndlessBreak = 5.f;
    if (AFighterPawn* Player = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0)))
    {
        Player->CurrentHull = FMath::Min(Player->MaxHull, Player->CurrentHull + Player->MaxHull*.3f);
        Player->CurrentShield = Player->MaxShield;
    }
    Announce(FString::Printf(TEXT("WAVE %d CLEARED"), EndlessWave), TEXT("Hull and shield repaired. The next wave is on its way."));
}

#pragma once

#include "CoreMinimal.h"

namespace MissionMenu
{
    struct FBrief
    {
        const TCHAR* Name;
        const TCHAR* Sector;
        const TCHAR* Task;
        const TCHAR* Orders;
        const TCHAR* Intel;
    };

    inline constexpr FBrief Missions[] = {
        {TEXT("DEFILERS"), TEXT("SIRIUS PRIME"), TEXT("DEFENSE"),
         TEXT("Repel three assault waves. Keep at least one defender alive."),
         TEXT("Hold E to climb or Q to dive under fire. Press X to loop around and reverse course.")},
        {TEXT("THE GATHERING"), TEXT("SIRIUS PRIME"), TEXT("EVACUATION"),
         TEXT("Escort at least one ally through the gate, then clear the raiders."),
         TEXT("Ships depart in pairs. Only ships that jump can join the next assault.")},
        {TEXT("SYSTEM'S EDGE"), TEXT("BORDER OUTPOST"), TEXT("ASSAULT"),
         TEXT("Destroy the outpost and its fleet. Keep one ally alive."),
         TEXT("Hit the picket in the corner first. Two squads regroup at the outpost under Twinboom cover.")},
        {TEXT("TRANSPORT ALLEY"), TEXT("WOLF 359"), TEXT("INTERDICTION"),
         TEXT("Stop every Atlas before it jumps. Clear the escorts and keep one ally alive."),
         TEXT("Watch the southern lane. Stay near the gate when the convoy splits.")},
        {TEXT("SIEGE LINES"), TEXT("WOLF 359"), TEXT("AMBUSH"),
         TEXT("Survive the ambush. Bring at least one ship through the line."),
         TEXT("Twinbooms cross the flanks. Break their firing line before the destroyers arrive.")},
        {TEXT("DESPERATE TIMES"), TEXT("TARYMAR"), TEXT("DEFENSE"),
         TEXT("Protect at least one orbital Citadel and break the siege."),
         TEXT("Fight under the Citadel guns. Pick off the bombers before engaging capital ships.")},
        {TEXT("STARBASE 69"), TEXT("CENTAURI"), TEXT("ESCORT"),
         TEXT("Keep the base intact, deliver at least six of twelve supplies and clear the raiders."),
         TEXT("Twinbooms cut across the convoy in wave two. Screen the incoming Nymphs.")},
        {TEXT("CARRIER BATTLE"), TEXT("SATURN"), TEXT("FLEET ACTION"),
         TEXT("Eliminate three carrier groups. Keep at least one ally alive."),
         TEXT("Twinbooms fly ahead of the Havens. Destroy carriers early to stop fighter launches.")},
        {TEXT("GOD OF WAR"), TEXT("MARS"), TEXT("SIEGE"),
         TEXT("Destroy all three outposts and the garrison. Keep one ally alive."),
         TEXT("The first breach draws a reserve wing. Leave room to evade the laser crossfire.")},
        {TEXT("APOCALYPSE NOW"), TEXT("EARTH"), TEXT("FINAL ASSAULT"),
         TEXT("Destroy the fortress, the outpost and the home fleet. Keep one ally alive."),
         TEXT("Twinbooms defend the fortress. Expect a last counterattack from the far side of Earth.")},
        {TEXT("CRIMSON ARMADA"), TEXT("PROXIMA RIFT"), TEXT("FLEET BATTLE"),
         TEXT("Shatter three massive Terran battlefleets in open deep space. Keep one ally alive."),
         TEXT("Fifty warships and five carriers clash across the rift. Burn down Havens and Bastions early.")},
        {TEXT("APOCALYPSE OUTPOST"), TEXT("OUTER RIM"), TEXT("TOTAL WAR"),
         TEXT("Destroy both Apocalypse Fortresses, three outposts and the reserve armadas."),
         TEXT("Our nemesis awaits with twin starbases and heavy reserves. Focus fire with the grand armada.")},
        {TEXT("NO ONE LEFT BEHIND"), TEXT("KUIPER GRAVEYARD"), TEXT("RESCUE"),
         TEXT("Clear the hunters around three stranded warships. Save at least one, then destroy the hunter carrier."),
         TEXT("A ship restarts its drives after seven quiet seconds and joins you. Sink the Haven quickly to cancel its escort.")},
        {TEXT("THREE KEYS"), TEXT("ORION GATES"), TEXT("CAPTURE"),
         TEXT("Capture three warp beacons in any order, then hold the network against a carrier group."),
         TEXT("Stay inside a ring to take it. Terran beacons keep calling patrols. Captured ones bring you reinforcements.")},
        {TEXT("HUNT THE SOVEREIGN"), TEXT("VEGA SHALLOWS"), TEXT("HUNT"),
         TEXT("Destroy the Terran flagship. It jumps away twice, so follow it and finish it before it escapes."),
         TEXT("Two shield tenders make it almost invulnerable. Kill them first. A friendly wolfpack waits at the last stop.")},
        {TEXT("LAST LIGHT"), TEXT("TARYMAR DEEP"), TEXT("LAST STAND"),
         TEXT("Keep Lantern Station alive for two minutes until the relief fleet arrives, then counterattack."),
         TEXT("Attacks come from every side. Breacher tugs do the most damage, so destroy them before they dock.")},
        {TEXT("SAFE PASSAGE"), TEXT("PALE GATE"), TEXT("ESCORT"),
         TEXT("Link up with Captain Voss's three scattered ships, then escort her carrier to the gate."),
         TEXT("Stay near a ship for three seconds to hand over our codes. The gate stays shut while the jammer ship lives.")},
        {TEXT("CROWN OF ASHES"), TEXT("THE CROWN"), TEXT("FINALE"),
         TEXT("Break three shield pylons, destroy the Crown Fortress and defeat the last Terran armada."),
         TEXT("Each pylon brings fresh ships on both sides. Stop the reactor tugs or they will repair the fortress.")},
        {TEXT("THE GARDEN"), TEXT("SIRIUS PRIME"), TEXT("DEFENSE"),
         TEXT("Stop the Syrrith seed ships, then destroy the carrier that brought them."),
         TEXT("Syrrith ships are quick and have strong shields, but thin hulls. Ion bolts strip them.")},
        {TEXT("THE HOLLOW"), TEXT("THE HOLLOW"), TEXT("THREE-WAY BATTLE"),
         TEXT("Destroy the Syrrith and the Ozuun flagship. Keep one ally alive."),
         TEXT("The two fleets fight each other as well. Ozuun hulls are tough, so let the Syrrith wear them down.")},
        {TEXT("FOUR FLEETS"), TEXT("THE STILL POINT"), TEXT("LAST BATTLE"),
         TEXT("Destroy the First Tree or the Last Stone. The other side will leave."),
         TEXT("The Tree has strong shields, the Stone a hull twice as tough. Both call a carrier and a battleship.")},
        // Not part of the campaign.
        {TEXT("THE LONG NIGHT"), TEXT("SIMULATION"), TEXT("ENDLESS"),
         TEXT("Survive as many waves as you can. The run ends when your ship is destroyed."),
         TEXT("Every second wave brings a refit, every third a friendly wing and every fifth a carrier. From wave six on, others join the war.")},
        {TEXT("FLIGHT SCHOOL"), TEXT("SIMULATION"), TEXT("TRAINING"),
         TEXT("Learn every control, one at a time, then win a small mock fight."),
         TEXT("Each lesson waits for you and shows your own key bindings. It takes about four minutes.")},
        {TEXT("CUSTOM BATTLE"), TEXT("SIMULATION"), TEXT("SKIRMISH"),
         TEXT("Choose the sector, the fleets and the number of waves."),
         TEXT("Your last setup is kept.")}
    };
    inline constexpr int32 Total = UE_ARRAY_COUNT(Missions);
    inline constexpr int32 Extras = 3;
    inline constexpr int32 Count = Total - Extras; // The campaign.
    inline constexpr int32 Finale = 18; // Ends the war with the Terrans and plays the epilogue.
    inline constexpr int32 Endless = Count + 1;
    inline constexpr int32 School = Count + 2;
    inline constexpr int32 Custom = Count + 3;

    // All coordinates are relative to the centre of the 1600 x 900 HUD safe area.
    inline constexpr float ListTop = -338.f, ListGap = 34.f; // The gap sets the extras apart.
    inline constexpr float RowHeight = (643.f - ListGap) / Total;
    inline FBox2D Row(int32 Number)
    {
        const float Top = ListTop + (Number-1)*RowHeight + (Number > Count ? ListGap : 0.f);
        return FBox2D({-740,Top},{-300,Top+RowHeight-3});
    }
    // The pages of the chooser. Add one before Count, with its name in PageNames.
    enum class EPage : uint8 { Map, Ships, Count };
    inline constexpr const TCHAR* PageNames[] = {TEXT("WAR MAP"), TEXT("SHIPS")};
    static_assert(UE_ARRAY_COUNT(PageNames) == int32(EPage::Count));
    inline FBox2D Tab(int32 Index) { return FBox2D({-276 + Index*124.,-414}, {-160 + Index*124.,-362}); }
    inline const FBox2D Map({-276,-338},{740,62});
    inline const FBox2D Hull({-740,318},{-300,380});
    inline const FBox2D Launch({414,312},{740,380});
    inline const FBox2D Difficulty({110,-414},{400,-362}); // The left half steps down, the right half up.
    inline const FBox2D Back({590,-414},{740,-362});
    inline const FBox2D OpenOptions({420,-414},{580,-362});
    inline const FBox2D OpenQuit({600,-414},{740,-362});

    // Where each mission lies on the war map, from its top left corner.
    inline constexpr float Route[][2] = {
        {78,306}, {126,272}, {206,322}, {278,268}, {322,232}, {392,290}, {466,236}, {536,306}, {592,262},
        {654,304}, {716,238}, {782,186}, {706,138}, {610,104}, {500,128}, {396,84}, {760,48}, {930,122},
        {196,218}, {98,164}, {202,96},
    };
    static_assert(UE_ARRAY_COUNT(Route) == Count);
    inline constexpr float NodeRadius = 15.f;
    inline FVector2D Node(int32 Number) { return Map.Min + FVector2D(Route[Number-1][0], Route[Number-1][1]); }
}

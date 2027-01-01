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
         TEXT("Our nemesis awaits with twin starbases and heavy reserves. Focus fire with the grand armada.")}
    };
    inline constexpr int32 Count = UE_ARRAY_COUNT(Missions);

    // All coordinates are relative to the centre of the 1600 x 900 HUD safe area.
    inline constexpr float RowHeight = 45.f;
    inline FBox2D Row(int32 Number)
    {
        const float Top = -234.f + (Number-1)*RowHeight;
        return FBox2D({-600,Top},{-80,Top+RowHeight-3});
    }
    inline const FBox2D Launch({75,218},{544,286});
    inline const FBox2D Back({415,-335},{600,-279});
    inline const FBox2D OpenOptions({255,-335},{420,-279});
    inline const FBox2D OpenQuit({436,-335},{600,-279});
}

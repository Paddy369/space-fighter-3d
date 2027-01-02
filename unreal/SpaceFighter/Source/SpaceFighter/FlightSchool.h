#pragma once

#include "CoreMinimal.h"

enum class EFlightAction : uint8;
enum class ECameraStyle : uint8;

// A guided lesson. Each step waits until the pilot has used its controls.
namespace FlightSchool
{
    enum class EStep : uint8
    {
        Throttle, Slide, Gunnery, Heat, Altitude, Boost, Loop, Targets, Weapons, Salvo, Orders, Camera, Fight, Count
    };
    inline constexpr int32 MaxParts = 2;
    inline constexpr float DoneSeconds = 1.3f;

    struct FState
    {
        EStep Step = EStep::Throttle;
        float Parts[MaxParts] = {}; // Progress of each control, 1 when done.
        float Age = 0.f, Done = 0.f;
        bool bSpoiled = false;      // The gun overheated.
        bool bDown = false;         // The mock fight is about to start again.
        int32 Ammo = 0;
        ECameraStyle View{};
    };
}

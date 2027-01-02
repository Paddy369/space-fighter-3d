#pragma once

#include "CoreMinimal.h"

class USaveGame;

// Saved games with a checksum and a second copy. The copy is written after the
// main file, so a crash while saving damages at most one of the two.
namespace SafeSave
{
    bool Write(USaveGame* Save, const FString& Slot);
    // Falls back to the copy. Null when there is no readable save.
    USaveGame* Read(const FString& Slot);
    bool Exists(const FString& Slot);

    template <typename T>
    T* Read(const FString& Slot) { return Cast<T>(Read(Slot)); }
}

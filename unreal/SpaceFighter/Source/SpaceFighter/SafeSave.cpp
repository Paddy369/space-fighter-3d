#include "SafeSave.h"

#include "GameFramework/SaveGame.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/Crc.h"

namespace
{
    constexpr uint32 Mark = 0x53465331; // "SFS1"
    constexpr int32 SaveHeaderSize = 2*sizeof(uint32);

    FString CopyOf(const FString& Slot) { return Slot + TEXT("_Copy"); }

    USaveGame* Load(const FString& Slot)
    {
        TArray<uint8> Data;
        if (!UGameplayStatics::DoesSaveGameExist(Slot, 0) || !UGameplayStatics::LoadDataFromSlot(Data, Slot, 0)) return nullptr;
        uint32 Header[2] = {};
        if (Data.Num() > SaveHeaderSize) FMemory::Memcpy(Header, Data.GetData(), SaveHeaderSize);
        if (Header[0] == Mark)
        {
            Data.RemoveAt(0, SaveHeaderSize);
            if (FCrc::MemCrc32(Data.GetData(), Data.Num()) != Header[1]) return nullptr;
            return UGameplayStatics::LoadGameFromMemory(Data);
        }
        // Saves from before the checksum start with Unreal's own tag.
        if (Data.Num() > 4 && FMemory::Memcmp(Data.GetData(), "GVAS", 4) == 0) return UGameplayStatics::LoadGameFromMemory(Data);
        return nullptr;
    }
}

bool SafeSave::Write(USaveGame* Save, const FString& Slot)
{
    TArray<uint8> Body;
    if (!Save || !UGameplayStatics::SaveGameToMemory(Save, Body)) return false;
    const uint32 Header[2] = {Mark, FCrc::MemCrc32(Body.GetData(), Body.Num())};
    TArray<uint8> Data;
    Data.Append(reinterpret_cast<const uint8*>(Header), SaveHeaderSize);
    Data.Append(Body);
    const bool bMain = UGameplayStatics::SaveDataToSlot(Data, Slot, 0);
    const bool bCopy = UGameplayStatics::SaveDataToSlot(Data, CopyOf(Slot), 0);
    return bMain || bCopy;
}

USaveGame* SafeSave::Read(const FString& Slot)
{
    if (USaveGame* Save = Load(Slot)) return Save;
    USaveGame* Save = Load(CopyOf(Slot));
    if (Save) UE_LOG(LogTemp, Warning, TEXT("%s could not be read. Its copy was used."), *Slot);
    return Save;
}

bool SafeSave::Exists(const FString& Slot)
{
    return UGameplayStatics::DoesSaveGameExist(Slot, 0) || UGameplayStatics::DoesSaveGameExist(CopyOf(Slot), 0);
}

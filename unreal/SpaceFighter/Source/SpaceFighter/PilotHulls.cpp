#include "PilotHulls.h"

#include "FleetCheckpoint.h"
#include "Kismet/GameplayStatics.h"
#include "MissionMenu.h"
#include "MissionOneDirector.h"

int32 PilotHulls::IndexOf(FName Key)
{
    for (int32 I = 0; I < Count; ++I) if (Key == All[I].Key) return I;
    return 0;
}

UCampaignRecord* AMissionOneDirector::LoadRecord()
{
    if (CampaignRecord) return CampaignRecord;
    const FString Slot = FleetSlotPrefix + TEXT("Record");
    const bool bUseSave = !bSelfReviewMode || ReviewSuite == TEXT("flight");
    if (bUseSave && UGameplayStatics::DoesSaveGameExist(Slot, 0)) CampaignRecord = Cast<UCampaignRecord>(UGameplayStatics::LoadGameFromSlot(Slot, 0));
    if (!CampaignRecord) CampaignRecord = NewObject<UCampaignRecord>(this);
    return CampaignRecord;
}

void AMissionOneDirector::SaveRecord()
{
    if (bSelfReviewMode && ReviewSuite != TEXT("flight")) return;
    if (!UGameplayStatics::SaveGameToSlot(LoadRecord(), FleetSlotPrefix + TEXT("Record"), 0))
        UE_LOG(LogTemp, Warning, TEXT("Could not save the mission grades."));
}

// Keeps the best grade of each campaign mission.
void AMissionOneDirector::RecordGrade()
{
    if (CurrentMission > MissionMenu::Count) return;
    const FString Order = TEXT("SABC");
    FString& Best = LoadRecord()->Grades.FindOrAdd(CurrentMission);
    int32 Old = Order.Len(), New = Order.Len();
    if (Best.Len()) Order.FindChar(Best[0], Old);
    if (MissionGrade.Len()) Order.FindChar(MissionGrade[0], New);
    if (New >= Old) return;
    const int32 Before = CountTopGrades();
    Best = MissionGrade;
    SaveRecord();
    for (const PilotHulls::FHull& Hull : PilotHulls::All)
        if (Hull.Unlock > Before && Hull.Unlock <= CountTopGrades())
            CaptionBody = FString::Printf(TEXT("New ship unlocked: %s. Choose it in the mission list.\n"), Hull.Name) + CaptionBody;
}

FString AMissionOneDirector::GetGrade(int32 Mission) const
{
    const FString* Found = CampaignRecord ? CampaignRecord->Grades.Find(Mission) : nullptr;
    return Found ? *Found : FString();
}

int32 AMissionOneDirector::CountTopGrades() const
{
    int32 Count = 0;
    if (CampaignRecord) for (const auto& Each : CampaignRecord->Grades) Count += Each.Value == TEXT("A") || Each.Value == TEXT("S");
    return Count;
}

int32 AMissionOneDirector::GetPilotHull() const
{
    const int32 Index = CampaignRecord ? PilotHulls::IndexOf(CampaignRecord->Hull) : 0;
    return PilotHulls::All[Index].Unlock <= CountTopGrades() ? Index : 0;
}

void AMissionOneDirector::CyclePilotHull()
{
    int32 Next = GetPilotHull();
    do Next = (Next + 1) % PilotHulls::Count; while (PilotHulls::All[Next].Unlock > CountTopGrades());
    LoadRecord()->Hull = PilotHulls::All[Next].Key;
    SaveRecord();
}

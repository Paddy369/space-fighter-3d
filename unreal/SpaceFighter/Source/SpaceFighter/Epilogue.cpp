// The ending after M18: the Crown breaks up, the surviving fleet flies home and the
// pilot's grades roll past. SPACE skips to the debrief.
#include "MissionOneDirector.h"

#include "AIShip.h"
#include "BattleAudio.h"
#include "Camera/CameraActor.h"
#include "FighterPawn.h"
#include "FleetCheckpoint.h"
#include "FlightDisplay.h"
#include "Kismet/GameplayStatics.h"
#include "MissionMenu.h"
#include "SpaceEffectActor.h"

namespace
{
    constexpr float FlightAt = 8.f, JumpAt = 18.f, CreditsAt = 25.f, EndAt = 41.f;
    const FVector Crown(46000, 0, 0);
    const FVector Lane(-70000, 0, 0); // Where the homeward fleet starts.
    constexpr float Cruise = 3200.f;
}

void AMissionOneDirector::StartEpilogue()
{
    if (CurrentMission != MissionMenu::Finale) return;
    // Remember the survivors, largest first, before the battlefield is cleared.
    TArray<AAIShip*> Alive;
    for (const auto& Ref : AlliedShips)
        if (Ref.IsValid() && !Ref->bDestroyed && !Ref->bEscaped && !Ref->IsStationary() && !Ref->bIsCarrierCraft) Alive.Add(Ref.Get());
    Alive.Sort([](const AAIShip& A, const AAIShip& B){ return A.GetShipLengthCm() > B.GetShipLengthCm(); });
    Homeward.Reset();
    for (const AAIShip* Ship : Alive) if (Homeward.Num() < 8) Homeward.Add(Ship->ShipKey);
    EpilogueTime = 0.f;
    EpilogueStep = 0;
    EpilogueFleet.Reset();
}

void AMissionOneDirector::EndEpilogue()
{
    if (!IsEpilogue()) return;
    EpilogueTime = -1.f;
    CaptionTitle = TEXT("THE CROWN HAS FALLEN  —  THE WAR IS OVER");
    CaptionBody = TEXT("Sirius Prime is avenged and the survivors are going home. Press SPACE to see what waits there.");
}

void AMissionOneDirector::UpdateEpilogue(float Dt)
{
    const float Was = EpilogueTime;
    EpilogueTime += Dt;
    const float T = EpilogueTime;
    auto Crossed = [Was, T](float Moment) { return Was < Moment && T >= Moment; };
    auto Aim = [this](const FVector& From, const FVector& At)
    {
        if (CutsceneCamera) CutsceneCamera->SetActorLocationAndRotation(From, (At - From).Rotation());
    };
    UWorld* World = GetWorld();

    if (EpilogueStep == 0)
    {
        EpilogueStep = 1;
        ClearAllShips();
        if (auto* Pilot = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(World, 0))) Pilot->HullMesh->SetVisibility(false, true);
        if (AAIShip* Fort = SpawnFleetShip(TEXT("fortress"), EShipFaction::Terran, Crown, FRotator(0, 20, 0), true))
        {
            Fort->SetActorTickEnabled(true);
            Fort->Behavior = EAIBehavior::StationaryOutpost;
            EpilogueFleet.Add(Fort);
        }
        CaptionTitle = TEXT("THE CROWN FALLS");
        CaptionBody = TEXT("The last shipyard of the long war burns out above the rings.");
    }

    if (T < FlightAt)
    {
        if ((FinaleExplosionTimer -= Dt) <= 0.f && T < 5.5f)
        {
            FinaleExplosionTimer = FMath::Lerp(.75f, .22f, T/5.5f);
            const FVector Where = Crown + FVector(FMath::RandPointInCircle(7000.f), FMath::FRandRange(200.f, 1800.f));
            ASpaceEffectActor::SpawnExplosion(World, Where, FMath::FRandRange(1.4f, 3.2f));
        }
        if (Crossed(3.6f) && EpilogueFleet.Num() && EpilogueFleet[0].IsValid()) EpilogueFleet[0]->ForceExplode(false);
        Aim(Crown + FRotator(0, 205.f + T*3.2f, 0).Vector()*(33000. + T*700.) + FVector(0, 0, 15000), Crown);
        return;
    }

    const FVector Anchor = Lane + FVector(Cruise*(T - FlightAt), 0, 0);
    if (EpilogueStep == 1)
    {
        EpilogueStep = 2;
        ClearAllShips();
        EpilogueFleet.Reset();
        EpilogueOffsets.Reset();
        auto Join = [this, &Anchor](FName Key, EShipFaction Side, const FVector& Offset)
        {
            AAIShip* Ship = SpawnFleetShip(Key, Side, Anchor + Offset, FRotator::ZeroRotator, true);
            if (!Ship) return;
            Ship->Behavior = EAIBehavior::Retreat; // Drives lit, straight ahead.
            Ship->SetActorTickEnabled(true);
            EpilogueFleet.Add(Ship);
            EpilogueOffsets.Add(Offset);
        };
        if (Homeward.IsEmpty()) Homeward = {TEXT("manta"), TEXT("sickle"), TEXT("talon"), TEXT("scarab")};
        for (int32 I = 0; I < Homeward.Num(); ++I)
        {
            const float Side = I % 2 ? 1.f : -1.f;
            Join(Homeward[I], EShipFaction::Katuri, FVector(-4200. - (I/2)*6200., Side*(3600. + (I/2)*1900.), -900. + (I % 3)*700.));
        }
        // Captain Voss and the crews who left with her fly on the far side.
        Join(TEXT("bastion"), EShipFaction::Terran, FVector(-9000, 17500, 1500));
        Join(TEXT("corsair"), EShipFaction::Terran, FVector(-4000, 14500, 400));
        Join(TEXT("corsair"), EShipFaction::Terran, FVector(-15500, 14000, 700));
        Join(LoadRecord()->Hull, EShipFaction::Katuri, FVector::ZeroVector); // The Vengeance leads and leaves last.
        CaptionTitle = TEXT("HOMEWARD");
        CaptionBody = TEXT("Two fleets that came to destroy each other leave the Crown side by side.");
        Story(TEXT("Home"), .4f);
        Story(TEXT("Peace"), .5f);
        Story(TEXT("Last"), .5f);
    }
    for (int32 I = 0; I < EpilogueFleet.Num(); ++I)
    {
        AAIShip* Ship = EpilogueFleet[I].Get();
        if (!Ship || Ship->bDestroyed) continue;
        // One after another they jump, four seconds after the order.
        const float Order = JumpAt - 4.2f + I*.45f + (I == EpilogueFleet.Num() - 1 ? 1.f : 0.f);
        if (Crossed(Order)) Ship->TriggerWarpOut();
        Ship->SetActorLocationAndRotation(Anchor + EpilogueOffsets[I], FRotator::ZeroRotator);
    }
    if (T < JumpAt - 1.f)
    {
        const float A = FMath::SmoothStep(0.f, 1.f, (T - FlightAt)/(JumpAt - 1.f - FlightAt));
        Aim(Anchor + FMath::Lerp(FVector(8500, -9500, 2300), FVector(-9000, -15500, 4600), A), Anchor + FMath::Lerp(FVector(-1500, 0, 0), FVector(-6000, 3500, 0), A));
    }
    else
    {
        // The camera stays behind and watches them go.
        const FVector Stop = Lane + FVector(Cruise*(JumpAt - 1.f - FlightAt) - 27000., -5000, 8500);
        Aim(Stop, Anchor + FVector(0, 2500, 0));
    }
    if (Crossed(CreditsAt))
    {
        CaptionTitle = TEXT("SPACE FIGHTER");
        CaptionBody = TEXT("Thank you for flying, Vengeance.");
        if (!bSelfReviewMode) UBattleAudio::PlayLocal(World, TEXT("Victory"), .36f);
    }
    if (T >= EndAt) EndEpilogue();
}

const TMap<int32, FString>& AMissionOneDirector::GetGrades()
{
    return LoadRecord()->Grades;
}

// The best grade of every mission, two columns, filled in one by one.
void FlightDisplay::DrawEpilogue(FDisplay& D, AMissionOneDirector& M)
{
    const float T = M.GetEpilogueTime() - CreditsAt;
    if (T < 0.f) return;
    const float X = D.W*.5f - 470, Y = D.H*.5f - 235;
    const float In = FMath::Min(1.f, T*1.5f);
    D.Box(X-30,Y-62,1000,532,Alpha(Ink,.78f*In));
    D.Box(X-30,Y-62,1000,2,Alpha(Cyan,In));
    D.Title(TEXT("SERVICE RECORD   /   KFS VENGEANCE"),X,Y-30,21,Alpha(Ice,In));
    const TMap<int32, FString>& Grades = M.GetGrades();
    for (int32 I = 0; I < MissionMenu::Count; ++I)
    {
        const float Show = FMath::Clamp((T - .5f - I*.22f)*3.f, 0.f, 1.f);
        const float L = X + (I/9)*490, Row = Y + 24 + (I%9)*45;
        const FString* Grade = Grades.Find(I+1);
        const bool bTop = Grade && (*Grade == TEXT("S") || *Grade == TEXT("A"));
        D.Box(L,Row-17,450,36,Alpha(Track,.5f*Show));
        D.Label(FString::Printf(TEXT("%02d"),I+1),L+14,Row,16,Alpha(Muted,Show));
        D.Title(MissionMenu::Missions[I].Name,L+52,Row,18,Alpha(Ice,Show),EAlign::Left,320);
        D.Title(Grade ? *Grade : TEXT("-"),L+428,Row,22,Alpha(!Grade ? Muted : bTop ? Mint : Amber,Show),EAlign::Right);
    }
    D.Title(FString::Printf(TEXT("SCORE   %06d"),M.Score),X+918,Y+24+9*45,20,Alpha(Cyan,FMath::Clamp((T-4.8f)*2.f,0.f,1.f)),EAlign::Right);
}

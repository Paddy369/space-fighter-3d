#include "FlightDisplay.h"
#include "FleetCommand.h"

#include "AIShip.h"
#include "CombatRegistry.h"
#include "EngineUtils.h"
#include "FighterPawn.h"
#include "FlightCombat.h"
#include "GameMenu.h"
#include "MissionOneDirector.h"
#include "Hazards.h"
#include "SolidRocks.h"
#include "SpacePowerup.h"
#include "TargetShip.h"

namespace FlightDisplay
{
    static float ResolveRadarRange(const AFighterPawn& Pawn, const AMissionOneDirector* M)
    {
        switch (Pawn.GetRadarZoomMode())
        {
            case 1: return 62000.f;
            case 2: return 120000.f;
            case 3: return 160000.f;
            default:
                if (!M) return 62000.f;
                if (M->CurrentMission >= 11) return 160000.f;
                if (M->CurrentMission == 2 || M->CurrentMission == 3 || M->CurrentMission >= 6) return 120000.f;
                return 62000.f;
        }
    }

    static void Scanner(FDisplay& D, const AFighterPawn& Pawn, const AMissionOneDirector* M)
    {
        const float Time = Pawn.GetWorld()->GetTimeSeconds();
        const FVector2D C(D.W-130,D.H-143);
        const float Range = ResolveRadarRange(Pawn, M);
        constexpr float R = 91.f;
        const FLinearColor Grid = Alpha(Cyan,.24f);
        D.Disc(C,R+11,Alpha(Panel,.95f),Alpha(Ink,.79f));
        D.Arc(C,R+10,0,360,Grid,1);
        D.Arc(C,R,0,360,Alpha(Cyan,.44f),1.45f);
        D.Arc(C,R*.5f,0,360,Grid,1);
        for (int32 I=0; I<4; ++I)
        {
            const FVector2D Dir = Polar(I*90.f);
            D.Line(C+Dir*9,C+Dir*R,Grid,1);
            D.Arc(C,R+10,I*90.f-10,I*90.f+10,Alpha(Cyan,.8f),2);
        }
        for (int32 I=0; I<36; ++I)
        {
            const FVector2D Dir = Polar(I*10.f);
            D.Line(C+Dir*(R-(I%3 ? 3 : 7)),C+Dir*R,Alpha(Muted,.72f),1.45f);
        }
        const float Sweep = Time*76.f;
        for (int32 I=0; I<18; ++I)
        {
            const float A = Sweep-I*3.f;
            const float Strength = .09f*(1.f-I/18.f);
            D.Tri(C,C+Polar(A,R),C+Polar(A-3,R),Alpha(Cyan,0),Alpha(Cyan,Strength),Alpha(Cyan,Strength));
        }
        D.Line(C,C+Polar(Sweep,R),Alpha(Cyan,.39f),1.3f);
        const FVector Origin = Pawn.GetActorLocation();
        const auto Plot = [&](const FVector& Point)
        {
            const FVector Delta = Point-Origin;
            return C + FVector2D(Delta.Y,-Delta.X).GetClampedToMaxSize(Range)*((R-6)/Range);
        };
        for (TActorIterator<AIonStorm> It(Pawn.GetWorld()); It; ++It)
        {
            // Shade the part of the storm that is in range.
            const FVector Delta = It->GetActorLocation()-Origin;
            const float Size = It->GetRadius()*((R-6)/Range);
            if (Delta.Size2D() > Range-It->GetRadius()*.5f) continue;
            const FVector2D P = Plot(It->GetActorLocation());
            D.Disc(P,Size,FLinearColor(.25f,.35f,1.f,.34f),FLinearColor(.3f,.2f,.9f,.06f));
            D.Arc(P,Size,0,360,FLinearColor(.4f,.5f,1.f,.55f),1.2f);
        }
        if (const auto* Field = UCombatRegistrySubsystem::Get(Pawn.GetWorld()))
            for (const auto& Ref : Field->GetRocks())
            {
                const float Size = Ref.IsValid() ? Ref->GetReach()*((R-6)/Range) : 0.f;
                if (!Ref.IsValid() || FVector::Dist2D(Ref->GetActorLocation(),Origin) > Range-Ref->GetReach()*.5) continue;
                const FVector2D P = Plot(Ref->GetActorLocation());
                D.Disc(P,Size,FLinearColor(.50f,.43f,.35f,.55f),FLinearColor(.34f,.29f,.24f,.45f));
                D.Arc(P,Size,0,360,FLinearColor(.78f,.68f,.55f,.8f),1.2f);
            }
        for (TActorIterator<ASpaceMine> It(Pawn.GetWorld()); It; ++It)
        {
            const FVector2D P = Plot(It->GetActorLocation());
            if (FVector::Dist2D(It->GetActorLocation(),Origin) < Range) D.Line(P+FVector2D(-2,-2),P+FVector2D(2,2),Coral,1.4f), D.Line(P+FVector2D(-2,2),P+FVector2D(2,-2),Coral,1.4f);
        }
        if (M)
        {
            D.Arc(Plot(M->BaseLocation),8,0,360,Alpha(Cyan,.56f));
            const int32 Mission = M->CurrentMission;
            if (Mission == 2 || Mission == 4 || Mission == 7 || Mission == 17)
            {
                const FLinearColor Hue = Mission == 4 ? Coral : Mission == 7 || Mission == 17 ? Mint : Amber;
                const FVector2D P = Plot(M->JumpPointLocation);
                D.Arc(P,7,0,360,Hue,2);
                D.Arc(P,10+FMath::Sin(Time*4),0,360,Alpha(Hue,.45f));
            }
            for (const FWarpBeacon& Beacon : M->GetBeacons())
                D.Arc(Plot(Beacon.Where),8,0,360,Beacon.bOurs ? Mint : Amber,2);
            for (const FMissionGoal& Goal : M->GetGoals())
            {
                if (!Goal.bMark || Goal.State != EGoalState::Active) continue;
                const FVector2D P = Plot(Goal.Ship.IsValid() ? Goal.Ship->GetActorLocation() : Goal.Where);
                D.Diamond(P,11+FMath::Sin(Time*4),Amber,1.6f);
            }
        }
        else
        {
            for (TActorIterator<ATargetShip> It(Pawn.GetWorld()); It; ++It)
            {
                if (!It->bDestroyed) D.Diamond(Plot(It->GetActorLocation()),6,Amber,2);
            }
        }
        if (const UCombatRegistrySubsystem* Reg = UCombatRegistrySubsystem::Get(Pawn.GetWorld()))
        {
            for (const TWeakObjectPtr<AAIShip>& WeakShip : Reg->GetAllShips())
            {
                const AAIShip* S = WeakShip.Get();
                if (!S || S->bDestroyed || S->bArriving || S->bEscaped || S->bCutsceneShip) continue;
                const FVector ShipLoc = S->GetActorLocation();
                const FVector2D P = Plot(ShipLoc);
                const bool Enemy = S->Faction != Pawn.GetFaction();
                const bool Locked = S == Pawn.GetLockedTarget();
                const FLinearColor Hue = Locked ? Amber : Enemy ? Coral : Cyan;
                if (S->IsStationary())
                {
                    D.Box(P.X-4,P.Y-4,8,8,Hue);
                    D.Arc(P,7,0,360,Hue,1.2f);
                }
                else if (S->bIsTransport)
                {
                    D.Diamond(P,5.6f,Enemy ? Amber : Mint,2.4f);
                    D.Diamond(P,2.2f,Enemy ? Amber : Mint,1.3f);
                }
                else if (S->bIsCarrier)
                {
                    D.Diamond(P,5.2f,Hue,2.1f);
                    D.Arc(P,7.2f,0,360,Alpha(Hue,0.85f),1.25f);
                }
                else if (S->GetShipLengthCm() > 3800.f)
                {
                    if (Enemy)
                    {
                        D.Tri(P+FVector2D(0,-6.4),P+FVector2D(-5.4,4.8),P+FVector2D(5.4,4.8),Hue);
                        D.Diamond(P,2.2f,Ice,1.2f);
                    }
                    else
                    {
                        D.Diamond(P,5.2f,Hue,2.2f);
                        D.Box(P.X-2.f,P.Y-2.f,4.f,4.f,Ice);
                    }
                }
                else if (Enemy)
                {
                    D.Tri(P+FVector2D(0,-4.4),P+FVector2D(-3.6,3.4),P+FVector2D(3.6,3.4),Hue);
                }
                else
                {
                    D.Diamond(P,3.2f,Hue,1.55f);
                }

                // Small elevation tick for ships > 10 m above or below the pilot.
                const float DZ = ShipLoc.Z - Origin.Z;
                if (FMath::Abs(DZ) > 1000.f)
                {
                    const FVector2D TickCenter = P + FVector2D(6.5f, DZ > 0.f ? -3.5f : 3.5f);
                    const float DirY = DZ > 0.f ? -2.2f : 2.2f;
                    const FLinearColor TickHue = DZ > 0.f ? Cyan : Amber;
                    D.Line(TickCenter + FVector2D(-2.2f, -DirY * 0.5f), TickCenter + FVector2D(0.f, DirY), TickHue, 1.2f);
                    D.Line(TickCenter + FVector2D( 2.2f, -DirY * 0.5f), TickCenter + FVector2D(0.f, DirY), TickHue, 1.2f);
                }
                if (Locked) D.Arc(P,9.5f,0,360,Amber,1.45f);
                // New arrivals ping for a few seconds.
                const float Age = S->GetGameTimeSinceCreation();
                if (Enemy && M && Age < 7.f && M->MissionElapsedSec > 9.f)
                {
                    const float Ping = FMath::Frac(Age*1.1f);
                    D.Arc(P,4+15*Ping,0,360,Alpha(Coral,1-Ping),1.8f);
                }
            }
            for (const TWeakObjectPtr<ASpacePowerup>& WeakPickup : Reg->GetPowerups())
            {
                const ASpacePowerup* Pickup = WeakPickup.Get();
                if (!Pickup) continue;
                const FVector2D P = Plot(Pickup->GetActorLocation());
                D.Disc(P,3.9f,Ice,Alpha(Amber,.62f+.36f*FMath::Sin(Time*11)));
            }
        }
        const FVector Fwd = Pawn.GetActorForwardVector();
        const FVector2D Nose(Fwd.Y,-Fwd.X), Wing(Fwd.X,Fwd.Y);
        D.Disc(C,9,Ink,Alpha(Ink,.05f));
        D.Tri(C+Nose*8,C-Nose*4+Wing*4,C-Nose*4-Wing*4,Ice);
        const FString RangeText = Range >= 100000.f
            ? FString::Printf(TEXT("RADAR   /   %.1f km  [N]"), Range * 0.00001f)
            : FString::Printf(TEXT("RADAR   /   %.0f m  [N]"), Range * 0.01f);
        D.Label(RangeText,C.X,D.H-25,15,Ice,EAlign::Center);
    }

    static void WeaponSymbol(FDisplay& D, FVector2D C, int32 Index, FLinearColor Hue)
    {
        switch (Index)
        {
            case 0:
                D.Line(C+FVector2D(-7,4),C+FVector2D(0,-5),Hue,2.6f);
                D.Line(C+FVector2D(-1,5),C+FVector2D(6,-4),Hue,2.6f);
                break;
            case 1:
                D.Line(C+FVector2D(-7,7),C+FVector2D(4,-4),Hue,3);
                D.Line(C+FVector2D(0,-4),C+FVector2D(9,-4),Hue,1.8f);
                D.Line(C+FVector2D(4,-9),C+FVector2D(4,0),Hue,1.8f);
                break;
            case 2:
                D.Tri(C+FVector2D(4,-9),C+FVector2D(-7,1),C+FVector2D(1,1),Hue);
                D.Tri(C+FVector2D(-4,9),C+FVector2D(7,-1),C+FVector2D(-1,-1),Hue);
                break;
            default:
                D.Tri(C+FVector2D(0,-9),C+FVector2D(-3,4),C+FVector2D(3,4),Hue);
                D.Tri(C+FVector2D(0,-2),C+FVector2D(-6,5),C+FVector2D(6,5),Hue);
                D.Box(C.X-1.6f,C.Y+6,3.2f,2.6f,Hue);
                break;
        }
    }

    static void Armament(FDisplay& D, const AFighterPawn& Pawn)
    {
        const float X = 26, Y = D.H-160;
        const FLinearColor Violet(.57f,.30f,1.f);
        struct FSlot { EPilotWeaponMode Mode; const TCHAR* Name; int32 Ammo; FLinearColor Hue; };
        const FSlot Slots[] = {
            {EPilotWeaponMode::Pulse, Pawn.HasTwinLaser() ? TEXT("LASERS") : TEXT("PULSE"), -1, Pawn.HasTwinLaser() ? Coral : Cyan},
            {EPilotWeaponMode::Beam, TEXT("BEAM"), Pawn.BeamAmmo, Violet},
            {EPilotWeaponMode::Bolt, TEXT("ION BOLT"), Pawn.BoltAmmo, Amber},
            {EPilotWeaponMode::Rockets, TEXT("ROCKETS"), Pawn.RocketAmmo, FLinearColor(1.f,.23f,.049f)}
        };
        D.Fade(X,Y,222,132,Alpha(Panel,.94f),Alpha(Panel,.67f));
        for (int32 I=0; I<4; ++I)
        {
            const FSlot& Slot = Slots[I];
            const bool Selected = Pawn.ActiveWeaponMode == Slot.Mode;
            const float Row = Y+18+I*32;
            const FLinearColor Hue = Selected ? Slot.Hue : Slot.Ammo ? Ice : Alpha(Muted,.83f);
            if (Selected)
            {
                D.Fade(X,Row-15,222,30,Alpha(Slot.Hue,.25f),Alpha(Slot.Hue,.08f));
                D.Box(X,Row-15,3.8f,30,Slot.Hue);
                D.Tri({X+222,Row-7},{X+228,Row},{X+222,Row+7},Slot.Hue);
            }
            D.Label(FString::Printf(TEXT("F%d"),I+1),X+15,Row,15,Selected ? Ice : Muted);
            WeaponSymbol(D,{X+57,Row},I,Alpha(Slot.Hue,Slot.Ammo ? 1.f : .53f));
            D.Title(Slot.Name,X+78,Row,16,Hue);
            D.Title(Slot.Ammo < 0 ? TEXT("INF") : FString::Printf(TEXT("%02d"),Slot.Ammo),
                    X+206,Row,16,Hue,EAlign::Right,44);
        }
        const auto* Command = Pawn.GetWorld()->GetSubsystem<UFleetCommandSubsystem>();
        if (const int32 Ready = Command ? Command->CountCommandable() : 0)
        {
            static const EWingOrder Orders[] = {EWingOrder::Attack,EWingOrder::Cover,EWingOrder::FormUp,EWingOrder::Free};
            static const TCHAR* Names[] = {TEXT("ATTACK"),TEXT("COVER ME"),TEXT("FORM UP"),TEXT("FREE")};
            const float L = X+238;
            D.Fade(L,Y-24,132,156,Alpha(Panel,.90f),Alpha(Panel,.5f));
            D.Label(TEXT("WINGS"),L+12,Y-9,13,Muted);
            D.Title(FString::FromInt(Ready),L+122,Y-9,14,Mint,EAlign::Right,40);
            for (int32 I=0; I<4; ++I)
            {
                const bool bActive = Command->GetOrder() == Orders[I];
                const float Row = Y+18+I*32;
                if (bActive)
                {
                    D.Fade(L,Row-15,132,30,Alpha(Mint,.25f),Alpha(Mint,.06f));
                    D.Box(L,Row-15,3,30,Mint);
                }
                D.Label(FString::FromInt(I+1),L+12,Row,15,bActive ? Ice : Muted);
                D.Title(Names[I],L+30,Row,14,bActive ? Mint : Alpha(Ice,.8f));
            }
        }
        if (Pawn.DoubleFireTimer > 0)
        {
            D.Fade(X,Y-35,222,32,Alpha(Ink,.95f),Alpha(Ink,.36f));
            D.Box(X,Y-33,3,28,Pink);
            D.Title(TEXT("DOUBLE FIRE"),X+15,Y-19,16,Pink);
            D.Label(FString::Printf(TEXT("%.1f s"),Pawn.DoubleFireTimer),X+206,Y-19,17,Ice,EAlign::Right);
        }
        if (Pawn.GetPickupBannerTimer() > 0 && !Pawn.GetPickupBannerText().IsEmpty() &&
            Pawn.GetPickupBannerText() != ASpacePowerup::LabelForType(EPowerupType::DoubleFire))
        {
            const float A = FMath::Min(1.f,Pawn.GetPickupBannerTimer()*1.8f);
            D.Fade(X,Y-75,310,35,Alpha(Ink,.9f*A),Alpha(Ink,.22f*A));
            D.Title(Pawn.GetPickupBannerText(),X+8,Y-58,17,Alpha(Pawn.GetPickupBannerColor(),A));
        }
    }

    static void Gauges(FDisplay& D, const AFighterPawn& Pawn, bool bCampaign)
    {
        const float CX = D.W*.5f, Y = D.H-74;
        const float Shield = Pawn.CurrentShield/FMath::Max(1.f,Pawn.MaxShield);
        const float Hull = Pawn.CurrentHull/FMath::Max(1.f,Pawn.MaxHull);
        const float Boost = Pawn.CurrentBoost/FMath::Max(1.f,Pawn.MaxBoost);
        const float Salvo = Pawn.GetSalvoReadyFraction();
        const float Pulse = .5f+.5f*FMath::Sin(9.f*Pawn.GetWorld()->GetTimeSeconds());
        const FLinearColor Warn = FLinearColor::LerpUsingHSV(Coral,Amber,Pulse);
        const FLinearColor ShieldColor = Shield < .25f ? Warn : Cyan;
        const FLinearColor HullColor = Hull < .30f ? Warn : Mint;
        const FLinearColor Body = Alpha(Panel,.90f);

        D.Box(CX-281,Y-50,562,99,Body);
        D.Quad({CX-281,Y-50},{CX-281,Y+49},{CX-293,Y+49},{CX-309,Y-50},Body,Body);
        D.Quad({CX+281,Y-50},{CX+309,Y-50},{CX+293,Y+49},{CX+281,Y+49},Body,Body);
        D.Fade(CX-309,Y-50,265,1.3f,Alpha(ShieldColor,.96f),Alpha(ShieldColor,.14f));
        D.Fade(CX+44,Y-50,265,1.3f,Alpha(Amber,.14f),Alpha(Amber,.96f));
        FString Class = Pawn.GetCurrentShipName();
        if (bCampaign)
        {
            Class.RemoveFromStart(TEXT("Katuri "));
            Class.RemoveFromStart(TEXT("Terran "));
            D.Title(Pawn.Callsign.ToUpper(),CX-282,Y-31,15,Ice,EAlign::Left,128);
            D.Label(Class,CX-83,Y-31,16,Muted,EAlign::Right,63);
        }
        else D.Title(Class.ToUpper(),CX-282,Y-31,15,Ice,EAlign::Left,195);
        const USpaceMenuSubsystem* Menu = USpaceMenuSubsystem::Get(Pawn.GetWorld());
        const FString CamKey = Menu ? Menu->GetKeyLabel(EFlightAction::ToggleCamera) : TEXT("C");
        const bool Tactical = Pawn.GetCameraStyle() == ECameraStyle::Tactical25D;
        D.Label(FString::Printf(TEXT("%s  /  %s"), *CamKey, Tactical ? TEXT("TACTICAL") : TEXT("CHASE")),
                CX+88,Y-31,15,Muted,EAlign::Left,104);
        D.Label(TEXT("ESC   MENU"),CX+282,Y-31,15,Muted,EAlign::Right,78);

        struct FGauge { const TCHAR* Name; float Amount; float Ratio; FLinearColor Hue; };
        const FGauge Gauges[] = {
            {TEXT("SHIELD"),Pawn.CurrentShield,Shield,ShieldColor},
            {TEXT("HULL"),Pawn.CurrentHull,Hull,HullColor},
            {TEXT("BOOST"),Pawn.CurrentBoost,Boost,Amber},
            {TEXT("SALVO"),Salvo*100,Salvo,Salvo >= .99f ? Pink : Muted}
        };
        for (int32 I=0; I<4; ++I)
        {
            const FGauge& Gauge = Gauges[I];
            const float X = CX + (I<2 ? -281 : 77);
            const float Row = Y+1+(I%2)*28;
            D.Label(Gauge.Name,X,Row,15,Gauge.Hue,EAlign::Left,48);
            D.Meter(X+54,Row-4,106,8,10,Gauge.Ratio,Gauge.Hue,
                    I == 0 ? D.ShieldTrail : I == 1 ? D.HullTrail : 0.f, I == 1 ? Amber : Ice);
            const FString Units = I == 3 && Salvo >= .99f ? TEXT("RDY") :
                I == 3 ? FString::Printf(TEXT("%.0f%%"),Gauge.Amount) : FString::Printf(TEXT("%.0f"),Gauge.Amount);
            D.Title(Units,X+204,Row,15,Ice,EAlign::Right,42);
        }
        // Signed altitude with a centre detent and a marker for either side.
        const float Height = Pawn.GetActorLocation().Z;
        const FLinearColor LiftColor = Height < -1.f ? Amber : Cyan;
        const FString UpKey = Menu ? Menu->GetKeyLabel(EFlightAction::Climb) : TEXT("E");
        const FString DownKey = Menu ? Menu->GetKeyLabel(EFlightAction::Dive) : TEXT("Q");
        D.Box(CX-129,Y-81,258,30,Body);
        D.Label(FString::Printf(TEXT("%s  UP"), *UpKey),CX-117,Y-66,14,Height > 1.f ? Cyan : Muted);
        D.Label(FString::Printf(TEXT("%s  DOWN"), *DownKey),CX+117,Y-66,14,Height < -1.f ? Amber : Muted,EAlign::Right);
        D.Title(FMath::Abs(Height) < 1.f ? TEXT("LEVEL") : FString::Printf(TEXT("%+.1f m"),Height*.01f),
                CX,Y-68,16,LiftColor,EAlign::Center);
        D.Box(CX-59,Y-57,118,2,Alpha(Muted,.4f));
        D.Box(CX-1,Y-60,2,7,Muted);
        const float AltRatio = FMath::Clamp(Height / FMath::Max(1.f, FlightCombat::GetPilotAltitude()), -1.f, 1.f);
        D.Box(CX+58*AltRatio-3,Y-59,6,6,LiftColor);

        const FVector2D Dial(CX,Y+6);
        const float Speed = Pawn.GetCurrentSpeedMs();
        const float Fraction = FMath::Clamp(Speed*100.f/FMath::Max(1.f,Pawn.MaxSpeed),0.f,1.f);
        const FLinearColor Hue = Pawn.IsBoosting() ? Amber : Cyan;
        D.Disc(Dial,56,Alpha(Panel,.87f),Alpha(Ink,.52f));
        D.Arc(Dial,50,154,386,Alpha(Muted,.4f),2);
        for (int32 I=0; I<25; ++I)
        {
            const FVector2D Dir = Polar(154+232*I/24.f);
            D.Line(Dial+Dir*(I%4 ? 47:43),Dial+Dir*52,
                   I <= Fraction*24 ? Hue : Alpha(Muted,.7f),I%4 ? 1.4f : 2.8f);
        }
        if (Fraction > .001f) D.Arc(Dial,55,154,154+232*Fraction,Hue,2.7f);
        D.Title(FString::Printf(TEXT("%03d"),FMath::RoundToInt(Speed)),CX,Y,29,Ice,EAlign::Center);
        D.Label(Pawn.IsBoosting() ? TEXT("BOOST") : TEXT("m/s"),CX,Y+24,16,Hue,EAlign::Center);
    }

    void DrawInstruments(FDisplay& D, const AFighterPawn& Pawn, const AMissionOneDirector* Mission)
    {
        Gauges(D,Pawn,Mission != nullptr);
        Armament(D,Pawn);
        Scanner(D,Pawn,Mission);
    }
}

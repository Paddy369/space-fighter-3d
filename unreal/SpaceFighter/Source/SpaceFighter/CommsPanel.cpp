// The face cam: a flickering hologram of the speaker beside the subtitle.
#include "FlightDisplay.h"

#include "Comms.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"

namespace FlightDisplay
{
    void DrawComms(FDisplay& D, const UWorld& World, FVector2D At)
    {
        const auto* Radio = World.GetSubsystem<UCommsSubsystem>();
        UCommsSubsystem::FView View;
        if (!Radio || !Radio->GetView(View) || View.Presence <= 0) return;

        constexpr float Face = 148.f, Width = 498.f, Height = 164.f;
        const float T = View.Time;
        const bool bHostile = View.Cast->bHostile;
        const FLinearColor Hue = bHostile ? Coral : Cyan;
        // The frame snaps open from its middle line, then the picture fades in.
        const float Open = FMath::InterpEaseOut(0.f,1.f,FMath::Min(1.f,View.Presence*1.7f),3.f);
        const float Lit = FMath::Clamp(View.Presence*2.2f-1.2f,0.f,1.f);
        const float X = At.X, Mid = At.Y+Height*.5f, Half = Height*.5f*Open;
        D.Fade(X,Mid-Half,Width,Half*2,Alpha(Ink,.95f),Alpha(Panel,.58f));
        D.Fade(X,Mid-Half,Width,1.6f,Hue,Alpha(Hue,.05f));
        D.Fade(X,Mid+Half-1.6f,Width,1.6f,Hue,Alpha(Hue,.05f));
        D.Box(X,Mid-Half,3,Half*2,Hue);
        if (Lit <= 0) return;

        // Bursts of interference, more of them on an intercepted signal.
        const int32 Beat = FMath::FloorToInt(T*14.f);
        FRandomStream Noise(Beat*7919+31);
        const bool bBurst = Lit < .98f || Noise.FRand() < (bHostile ? .17f : .05f);
        const FVector2D F(X+11,At.Y+8);
        D.Box(F.X,F.Y,Face,Face,Ink);
        if (View.Face)
        {
            const FVector2D Cell(1./UCommsSubsystem::Poses,1./UCommsSubsystem::Rows);
            const bool bBlink = FMath::Fmod(T+1.1f,3.7f) < .13f;
            const int32 Mouth = UCommsSubsystem::MouthAt(View,T);
            const int32 Row = Mouth == 0 && bBlink ? 4 : Mouth;
            const float Sway = FMath::Frac(T/5.6f)*UCommsSubsystem::Poses;
            const int32 Pose = FMath::FloorToInt(Sway)%UCommsSubsystem::Poses;
            const float Mix = FMath::SmoothStep(0.f,1.f,FMath::Frac(Sway));
            const float Flicker = .93f+.07f*FMath::Sin(T*47.f);
            const int32 Strips = bBurst ? 9 : 1;
            for (int32 I=0; I<Strips; ++I)
            {
                // A burst shifts bands of the picture sideways.
                const float Shift = bBurst ? Noise.FRandRange(-9.f,9.f)*(Noise.FRand() < .55f) : 0.f;
                const float Top = float(I)/Strips, Size = 1.f/Strips;
                // Inset half a texel so that neighbouring cells cannot bleed in.
                const FVector2D Inset = Cell*.006, Part = (Cell-Inset*2)*FVector2D(1,Size);
                for (int32 Layer=0; Layer<2; ++Layer)
                {
                    const int32 Column = (Pose+Layer)%UCommsSubsystem::Poses;
                    const FVector2D UV = FVector2D(Column,Row)*Cell+Inset+FVector2D(0,(Cell.Y-Inset.Y*2)*Top);
                    const float Opacity = Lit*(Layer ? Mix : 1.f);
                    const float Left = FMath::Max(0.f,Shift), Cut = FMath::Abs(Shift)/Face;
                    D.Picture(View.Face,F.X+Left,F.Y+Face*Top,Face*(1-Cut),Face*Size,
                              UV+FVector2D(Shift < 0 ? Part.X*Cut : 0,0),Part*FVector2D(1-Cut,1),
                              FLinearColor(Flicker,Flicker,Flicker,Opacity));
                }
            }
        }
        // Hologram glass: scan lines, a rolling band and a tinted edge.
        for (float Y=1.5f; Y<Face; Y+=4.f) D.Box(F.X,F.Y+Y,Face,1.3f,Alpha(Ink,.30f*Lit));
        const float Roll = FMath::Frac(T*.23f)*(Face+40)-40;
        const float RollTop = FMath::Max(0.f,Roll), RollEnd = FMath::Min(Face,Roll+40);
        if (RollEnd > RollTop) D.Box(F.X,F.Y+RollTop,Face,RollEnd-RollTop,Alpha(Hue,.06f*Lit));
        D.Fade(F.X,F.Y,Face*.3f,Face,Alpha(Hue,.16f*Lit),Alpha(Hue,0));
        D.Fade(F.X+Face*.7f,F.Y,Face*.3f,Face,Alpha(Hue,0),Alpha(Hue,.16f*Lit));
        if (bBurst)
            for (int32 I=0; I<5; ++I)
                D.Box(F.X+Noise.FRandRange(0.f,70.f),F.Y+Noise.FRandRange(2.f,Face-6),Noise.FRandRange(20.f,76.f),
                      Noise.FRandRange(1.f,4.f),Alpha(Ice,.34f*Lit));
        for (const FVector2D& Corner : {FVector2D(0,0),FVector2D(1,0),FVector2D(0,1),FVector2D(1,1)})
        {
            const FVector2D P = F+Corner*Face, Out(Corner.X ? -15 : 15,Corner.Y ? -15 : 15);
            D.Line(P,P+FVector2D(Out.X,0),Hue,2.2f);
            D.Line(P,P+FVector2D(0,Out.Y),Hue,2.2f);
        }
        // Everything from here sits above the picture.
        const float L = F.X+Face+16, R = X+Width-14;
        D.Title(View.Cast->Name,L,At.Y+21,18,Alpha(Ice,Lit),EAlign::Left,R-L-4);
        D.Label(View.Cast->Role,L,At.Y+42,13,Alpha(Hue,Lit),EAlign::Left,190);
        if (FMath::Fmod(T,.9f) < .6f || !bHostile)
            D.Label(bHostile ? TEXT("HOSTILE SIGNAL") : TEXT("SECURE"),R,At.Y+42,13,Alpha(bHostile ? Amber : Mint,Lit),EAlign::Right);
        TArray<FString> Lines;
        D.Wrap(View.Line->Text,17.5f,R-L,Lines);
        for (int32 I=0; I<Lines.Num(); ++I) D.Label(Lines[I],L,At.Y+66+I*20,17.5f,Alpha(Ice,Lit));
        // The voice as it was over the last second and a half.
        for (int32 I=0; I<30; ++I)
        {
            const int32 Level = UCommsSubsystem::MouthAt(View,T-(29-I)*.05f);
            const float Bar = 1.6f+Level*3.1f;
            D.Box(L+I*5.f,At.Y+Height-13-Bar*.5f,3,Bar,Alpha(Hue,Lit*(.25f+.75f*I/29.f)));
        }
    }
}

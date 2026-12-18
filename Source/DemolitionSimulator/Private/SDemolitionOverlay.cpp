#include "SDemolitionOverlay.h"
#include "DemolitionPlayerController.h"
#include "DemolitionCharacter.h"
#include "DemolitionExcavatorPawn.h"
#include "DemolitionEconomy.h"
#include "DestructibleAssetActor.h"
#include "Rendering/DrawElements.h"
#include "Styling/CoreStyle.h"
#include "Engine/World.h"

void SDemolitionOverlay::Construct(const FArguments& Args)
{
    Owner = Args._Owner;
    ForceVolatile(true);
}

int32 SDemolitionOverlay::ButtonAt(FVector2D P) const
{
    for (const auto& Pair : Buttons) if (Pair.Value.ContainsPoint(P)) return Pair.Key;
    return -1;
}

void SDemolitionOverlay::SetSlider(FVector2D P)
{
    const auto* B=Buttons.Find(Dragging);
    if (B && Owner.IsValid()) Owner->AdjustSetting(Dragging,(P.X-B->Left)/(B->Right-B->Left));
}

FReply SDemolitionOverlay::OnMouseButtonDown(const FGeometry& G,const FPointerEvent& E)
{
    const FVector2D P=G.AbsoluteToLocal(E.GetScreenSpacePosition());
    const int32 Key=ButtonAt(P);
    if (E.GetEffectingButton()!=EKeys::LeftMouseButton || !Owner.IsValid()) return FReply::Handled();
    if (Key==51 || (Key>=55 && Key<=57)) Owner->AdjustSetting(Key,0);
    else if (Key>=50 && Key<=54)
    {
        Dragging=Key;
        SetSlider(P);
        return FReply::Handled().CaptureMouse(SharedThis(this));
    }
    else if (Key>=0) Owner->MenuAction(Key);
    return FReply::Handled();
}

FReply SDemolitionOverlay::OnMouseButtonUp(const FGeometry& G,const FPointerEvent& E)
{
    if (Dragging>=0 && E.GetEffectingButton()==EKeys::LeftMouseButton)
    {
        SetSlider(G.AbsoluteToLocal(E.GetScreenSpacePosition()));
        Dragging=-1;
        return FReply::Handled().ReleaseMouseCapture();
    }
    return FReply::Handled();
}

FReply SDemolitionOverlay::OnMouseMove(const FGeometry& G,const FPointerEvent& E)
{
    const FVector2D P=G.AbsoluteToLocal(E.GetScreenSpacePosition());
    Hovered=ButtonAt(P);
    if (Dragging>=0 && HasMouseCapture()) SetSlider(P);
    return FReply::Handled();
}

int32 SDemolitionOverlay::OnPaint(const FPaintArgs&, const FGeometry& G, const FSlateRect&, FSlateWindowElementList& Out,
                                  int32 Layer, const FWidgetStyle&, bool) const
{
    auto* PC = Owner.Get();
    if (!PC || !PC->Site || !PC->Bank || !PC->Save || !PC->Save->State) return Layer;
    const auto* Site = PC->Site.Get();
    const auto* State = PC->Save->State.Get();
    const auto Money = &UDemolitionCatalog::Money;
    const auto& Core = FCoreStyle::Get();
    const auto* White = Core.GetBrush("WhiteBrush");
    const FVector2D Size = G.GetLocalSize();
    const float S = FMath::Max(.1f,float(FMath::Min(Size.X/1440,Size.Y/810)));
    const float W = Size.X/S, H = Size.Y/S, X = W*.5f, Y = H*.5f;
    const FLinearColor Ink(.009f,.017f,.026f,.94f), Panel(.021f,.038f,.056f,.94f), Teal(.18f,.87f,.76f),
        Gold(1,.61f,.105f), Light(.9f,.95f,1), Muted(.47f,.61f,.7f), Line(.086f,.125f,.155f), Red(1,.235f,.12f);
    const double Now = PC->GetWorld()->GetTimeSeconds();
    const int32 Tier = PC->Driving() ? 4 : State->SelectedHandTool;
    auto Geo = [&](float L,float T,float A,float B)
    {
        return G.ToPaintGeometry(FVector2f(A*S,B*S),FSlateLayoutTransform(FVector2f(L*S,T*S)));
    };
    auto Box = [&](float L,float T,float A,float B,FLinearColor Color)
    {
        if (A > 0 && B > 0) FSlateDrawElement::MakeBox(Out,Layer,Geo(L,T,A,B),White,ESlateDrawEffect::None,Color);
    };
    auto Text = [&](float L,float T,const FString& Value,int32 Px,FLinearColor Color,bool Bold = false)
    {
        const auto Font = FCoreStyle::GetDefaultFontStyle(Bold ? "Bold" : "Regular", FMath::Max(6,FMath::RoundToInt(Px*S)));
        FSlateDrawElement::MakeText(Out,Layer+1,Geo(L,T,900,65),Value,Font,ESlateDrawEffect::None,Color);
    };
    auto Bar = [&](float L,float T,float A,float Ratio,FLinearColor Color)
    {
        Box(L,T,A,6,Line);
        Box(L,T,A*FMath::Clamp(Ratio,0.f,1.f),6,Color);
    };
    auto Button = [&](int32 Id,float L,float T,float A,float B,const FString& Value,bool Active = false)
    {
        Buttons.Add(Id,FSlateRect(L*S,T*S,(L+A)*S,(T+B)*S));
        const bool Hot = Id == Hovered;
        Box(L,T,A,B,Hot ? Teal : (Active ? FLinearColor(.037f,.155f,.163f) : Panel));
        Box(L,T,4,B,Active ? Teal : Gold);
        Text(L+15,T+((Id>=20 && Id<23 && !PC->Save->bPreview) ? 6 : 12),Value,15,Hot ? Ink : Light,true);
    };
    Buttons.Reset();
    const int32 Map = PC->Save->bPreview ? -1 : State->CurrentMap;
    if (!PC->bMenu)
    {
    Box(30,28,382,170,Ink);
    Box(30,28,5,170,Gold);
    FString Area = UDemolitionCatalog::PadLabel(State->SpawnPad,Map);
    if (Map >= 0 && PC->GetPawn())
    {
        const FVector Pos = PC->GetPawn()->GetActorLocation();
        if (Map == 0) Area = Pos.X > 24000 ? TEXT("罗塞塔石碑展厅") : Pos.X > 9000 ? (Pos.Z > 1200 ? TEXT("玻璃穹顶") : TEXT("大中庭")) : TEXT("南立面与正门广场");
        if (Map == 1) Area = Pos.X > 24500 ? TEXT("东厅") : Pos.X > 20000 ? TEXT("椭圆办公室") : Pos.X > 9000 ? TEXT("中央大厅") : Pos.X > 0 ? TEXT("北门廊") : TEXT("南草坪与门廊");
        if (Map == 2) Area = Pos.Z > 2200 ? TEXT("重檐作业平台") : Pos.X < -3700 ? TEXT("广场与台基") : Pos.X < -1500 ? TEXT("月台与朱红柱廊") : TEXT("宝座大厅");
    }
    Text(52,43,UDemolitionCatalog::MapLabel(State->CurrentMap)+TEXT("   /   ")+Area,15,Teal,true);
    Text(52,68,Money(State->WalletGold),30,Light,true);
    Text(272,81,FText::AsNumber(State->WalletGold).ToString()+TEXT(" G"),15,Gold,true);
    const float Rate = Site->ContractValue ? float(Site->Earned)/Site->ContractValue : 0;
    Text(53,123,FString::Printf(TEXT("已拆  %s  /  %s"),*Money(Site->Earned),*Money(Site->ContractValue)),14,Muted);
    Text(320,123,FString::Printf(TEXT("%.1f%%"),100*Rate),14,Teal,true);
    Bar(53,156,336,Rate,Teal);
    Text(53,168,PC->Save->bPreview ? TEXT("自由练习    /    独立存档") : TEXT("世界地标拆迁合约"),11,Muted,true);
    if (Site->Combo)
    {
        Box(30,205,382,65,Ink);
        Text(51,215,FString::Printf(TEXT("%02d   COMBO"),Site->Combo),19,Gold,true);
        Text(233,218,TEXT("+")+Money(Site->ComboGold),17,Light,true);
        Bar(52,253,337,(Site->ComboEnd-Now)/UDemolitionWorldSubsystem::ComboWindow,Gold);
    }
    if (Now < Site->ChainEnd && Site->ChainBreaks > 0)
    {
        Box(30,276,382,46,Ink);
        Box(30,276,5,46,Teal);
        Text(51,286,FString::Printf(TEXT("连锁坍塌  ×%d     +%s"),Site->ChainBreaks,*Money(Site->ChainGold)),16,Teal,true);
    }
    Box(W-375,28,345,49,Ink);
    Text(W-358,40,Map < 0 ? TEXT("[B]  作业中心       [F5]  保存") : TEXT("[B] 作业中心    [G] 定位    [F5] 保存"),15,Light,true);
    const auto* Target=IsValid(PC->Focus) ? PC->Focus.Get() :
        (Now<Site->ContactEnd ? Site->LastContact.Get() : nullptr);
    const bool InRange=IsValid(PC->Focus) && PC->RangeShortfall<=0;
    const bool Locked=InRange && PC->Focus->Spec.MinTier>Tier;
    const bool Hit=Now<Site->MarkerEnd;
    const FLinearColor Cross=!InRange ? Light : Locked ? Red : (Hit && Site->bShatter ? Gold : Teal);
    const FString Hint=!PC->Focus ? TEXT("") : !InRange ?
        FString::Printf(TEXT("靠近 %.1f m"),FMath::Max(.1,PC->RangeShortfall*.01)) : Locked ?
        FString::Printf(TEXT("需升级【%s】"),*UDemolitionCatalog::Tool(PC->Focus->Spec.MinTier).Label) : TEXT("");
    const float Len=InRange ? 11 : 7, Gap=InRange ? 6 : 4;
    for (float D : {-Len-Gap,Gap})
    {
        Box(X+D-1,Y-2,Len+2,4,Ink);
        Box(X-2,Y+D-1,4,Len+2,Ink);
        Box(X+D,Y-1,Len,2,Cross);
        Box(X-1,Y+D,2,Len,Cross);
    }
    Box(X-1.5f,Y-1.5f,3,3,Cross);
    if (Hit)
    {
        const float Radius=Site->bShatter ? 23 : 16;
        for (int32 I : {-1,1}) for (int32 J : {-1,1})
        {
            TArray<FVector2f> Points = {FVector2f((X+I*8)*S,(Y+J*8)*S),FVector2f((X+I*Radius)*S,(Y+J*Radius)*S)};
            FSlateDrawElement::MakeLines(Out,Layer+2,Geo(0,0,W,H),Points,ESlateDrawEffect::None,
                Site->bShatter ? Gold : Light,true,(Site->bShatter ? 4 : 2.6f)*S);
        }
    }
    if (!Hint.IsEmpty())
    {
        Box(X+33,Y-15,Locked ? 200 : 125,32,Ink);
        if (Locked)
        {
            Box(X+44,Y-2,14,10,Red);
            Box(X+46,Y-8,10,7,Red);
            Box(X+48,Y-6,6,4,Ink);
        }
        Text(X+(Locked ? 65 : 45),Y-11,Hint,14,Cross,true);
    }
    if (PC->Worker && PC->Worker->Charging())
    {
        const float Q=PC->Worker->ChargeLevel();
        Box(X-101,Y+38,202,46,Ink);
        Text(X-88,Y+40,FString::Printf(TEXT("铁锤蓄力           %3.0f %%"),100*Q),13,Gold,true);
        Bar(X-88,Y+69,176,Q,Gold);
    }
    if (IsValid(Target))
    {
        const auto& Data = Target->Spec;
        const auto& P = PC->Bank->Progress(Target->StableId);
        const float L = W-375, T = 85;
        Box(L,T,345,157,Ink);
        Box(L,T,4,157,Cross);
        Text(L+17,T+12,Data.Label,17,Light,true);
        Text(L+17,T+44,FString::Printf(TEXT("%s   P%d       HP  %d / %d"),*Data.MaterialName(),Data.MinTier,Data.MaxHP-P.LostHP,Data.MaxHP),14,Muted);
        Bar(L+17,T+72,310,1-P.DamageBP/10000.f,Cross);
        Text(L+17,T+88,FString::Printf(TEXT("D %.1f%%    F %.1f%%    余 %s"),P.DamageBP*.01,P.FractureBP*.01,*Money(Data.ValueGold-P.PaidGold)),14,Light);
        const FString Status=!Hint.IsEmpty() ? Hint : !InRange ? TEXT("已命中") :
            P.DamageBP==10000 ? TEXT("追打粗块，回收剩余价值") : TEXT("射程内   ·   可破拆");
        Text(L+17,T+120,Status,14,Cross,true);
    }
    int32 Row=0;
    for (int32 I=Site->Popups.Num()-1; I>=0 && Row<3; --I)
    {
        const auto& Popup=Site->Popups[I];
        FLinearColor Fade = Gold;
        Fade.A = FMath::Clamp(float((1.05-Now+Popup.Start)*2),0.f,1.f);
        const float Top=Y-53-53*(Now-Popup.Start)-26*Row++;
        const FString Amount = TEXT("+")+Money(Popup.Gold);
        Text(X-137,Top+2,Amount,22,FLinearColor(.008f,.012f,.016f,Fade.A),true);
        Text(X-139,Top,Amount,22,Fade,true);
    }
    if (!PC->Driving())
    {
        Box(X-242,H-142,484,32,Ink);
        Text(X-220,H-137,TEXT("左键挥击       Shift 冲刺       空格跳跃       Ctrl 蹲下追打碎块"),13,Light,true);
        for (int32 I = 1; I <= 4; ++I)
        {
            const auto& Tool = UDemolitionCatalog::Tool(I);
            const float L = X-448+226*(I-1);
            Box(L,H-104,219,76,Ink);
            Box(L,H-104,219,4,Tier == I ? Gold : Line);
            Text(L+15,H-92,FString::Printf(TEXT("[%d]   %s"),I,*Tool.Label),16,Tier == I ? Gold : Light,true);
            Text(L+16,H-60,State->Owns(I) ? (I == 4 ? TEXT("召唤   /   E 上车") : I == 3 ? TEXT("右键蓄力重击") : TEXT("已解锁")) : Money(Tool.PriceGold),13,Muted);
        }
    }
    else
    {
        const auto* M = PC->Machine.Get();
        Box(X-565,H-116,1130,88,Ink);
        Text(X-544,H-104,FString::Printf(TEXT("履带  %.1f km/h      回转 %.0f°      动臂 %.0f°     斗杆 %.0f°     铲斗 %.0f°      作业半径 %.2f m"),
             FMath::Abs(M->Tracks->Speed)*.036,M->CabYaw,M->BoomPitch,M->StickPitch,M->BucketPitch,FVector::Dist(M->Boom->GetComponentLocation(),M->Tooth(1))*.01),16,Gold,true);
        Text(X-544,H-67,M->bManual ?
            TEXT("手动液压    C 智能瞄准      J/L 回转    I/K 动臂    U/O 斗杆    N/M 铲斗    滚轮变焦    左键横扫    右键震地    E 下车") :
            TEXT("智能瞄准    C 手动液压      WASD 行驶    左键横扫    右键震地    滚轮变焦    V 全景    空格制动    R 复位    E 下车"),14,Teal,true);
    }
    }
    else
    {
        Layer += 3;
        Box(0,0,W,H,FLinearColor(0,0,0,.66f));
        const float L=X-643, T=Y-307;
        Box(L,T,940,614,Ink);
        Box(L,T,940,5,Gold);
        const float R=L+954;
        Box(R,T,332,614,Ink);
        Box(R,T,332,5,Teal);
        Text(R+25,T+29,TEXT("操作设置"),22,Light,true);
        Text(R+25,T+76,TEXT("01    鼠标视角"),15,Teal,true);
        auto Slider=[&](int32 Id,float At,const FString& Label,float Ratio,const FString& Value)
        {
            const float Start=R+27, End=Start+278, Top=T+At;
            const bool Hot=Hovered==Id || Dragging==Id;
            Text(Start,Top,Label,15,Light,true);
            Text(End-55,Top,Value,14,Hot ? Gold : Teal,true);
            Buttons.Add(Id,FSlateRect(Start*S,(Top+22)*S,End*S,(Top+59)*S));
            Bar(Start,Top+38,278,Ratio,Hot ? Gold : Teal);
            Box(Start+278*Ratio-5,Top+31,10,20,Hot ? Gold : Light);
        };
        Slider(50,110,TEXT("鼠标灵敏度"),(State->MouseSensitivity-.2f)/2.8f,FString::Printf(TEXT("%.2f"),State->MouseSensitivity));
        Text(R+27,T+179,TEXT("反转 Y 轴"),15,Light,true);
        Buttons.Add(51,FSlateRect((R+24)*S,(T+170)*S,(R+307)*S,(T+215)*S));
        Text(R+196,T+180,State->bInvertY ? TEXT("开启") : TEXT("关闭"),13,Muted);
        Box(R+250,T+180,55,23,State->bInvertY ? Teal : Line);
        Box(R+(State->bInvertY ? 283 : 254),T+183,18,17,Hovered==51 ? Gold : Light);
        Box(R+26,T+220,280,1,Line);
        Text(R+25,T+235,TEXT("02    音量"),15,Teal,true);
        auto Percent=[](float V){return FString::Printf(TEXT("%d%%"),FMath::RoundToInt(V*100));};
        Slider(52,268,TEXT("主音量"),State->MasterVolume,Percent(State->MasterVolume));
        Slider(53,331,TEXT("破坏音效"),State->DestructionVolume,Percent(State->DestructionVolume));
        Slider(54,394,TEXT("载具音量"),State->VehicleVolume,Percent(State->VehicleVolume));
        Box(R+26,T+460,280,1,Line);
        Text(R+25,T+470,TEXT("03    画质档位"),15,Teal,true);
        Button(55,R+26,T+505,124,44,FParse::Param(FCommandLine::Get(),TEXT("d3d11")) ? TEXT("原生 DX11") : TEXT("超高 Lumen"),State->VisualQuality==0);
        Button(56,R+154,T+505,82,44,TEXT("高画质"),State->VisualQuality==1);
        Button(57,R+240,T+505,66,44,TEXT("流畅"),State->VisualQuality==2);
        Text(R+27,T+564,TEXT("设置立即生效，返回时自动保存"),13,Muted);
        Text(L+32,T+25,TEXT("作业中心"),27,Light,true);
        Text(L+258,T+35,Money(State->WalletGold)+TEXT("    /    ")+FText::AsNumber(State->WalletGold).ToString()+TEXT(" G"),18,Gold,true);
        Button(0,L+754,T+26,154,49,TEXT("返回  [B]"));
        Text(L+32,T+97,TEXT("01    装备升级"),15,Teal,true);
        for (int32 I = 1; I <= 4; ++I)
        {
            const auto& Tool = UDemolitionCatalog::Tool(I);
            const FString Action = State->Owns(I) ? (I == 4 ? TEXT("召唤") : TEXT("装备")) : Money(Tool.PriceGold);
            Button(I,L+32+(I-1)*221,T+130,212,57,Tool.Label+TEXT("   ")+Action,Tier == I);
        }
        Text(L+32,T+215,PC->Save->bPreview ? TEXT("02    选择练习场    /    独立存档") : TEXT("02    世界地标拆迁合约    /    三图独立进度"),15,Teal,true);
        Text(L+32,T+333,TEXT("03    传送至工作位"),15,Teal,true);
        for (int32 I = 0; I < 3; ++I)
        {
            Button(20+I,L+32+I*295,T+249,285,Map<0 ? 56 : 68,UDemolitionCatalog::MapLabel(I),State->CurrentMap == I);
            if (Map>=0)
            {
                const FString Prefix = UDemolitionCatalog::MapCode(I)+TEXT("_");
                int64 Amount=0, Received=0;
                for (const auto& M : PC->Save->Catalog->Modules)
                    if (M.Key.ToString().StartsWith(Prefix)) Amount+=M.Value.ValueGold*M.Value.Count;
                for (const auto& P : State->Entries)
                    if (P.Value.TypeId.ToString().StartsWith(Prefix)) Received+=P.Value.PaidGold;
                const float Ratio=Amount ? float(Received)/Amount : 0;
                const float Column=L+47+I*295;
                Text(Column,T+282,Money(Received)+TEXT(" / ")+Money(Amount),12,Hovered==20+I ? Ink : Muted);
                Text(Column+181,T+257,FString::Printf(TEXT("%.1f%%"),100*Ratio),13,Hovered==20+I ? Ink : Teal,true);
                Bar(Column,T+306,254,Ratio,Teal);
            }
            Button(30+I,L+32+I*295,T+366,285,56,UDemolitionCatalog::PadLabel(I,Map),State->SpawnPad == I);
        }
        if (Map >= 0) Button(40,L+32,T+429,876,45,PC->Driving() ?
            TEXT("[G]   定位重型目标    /    携挖掘机前往作业位，右键破拆") :
            TEXT("[G]   定位可拆目标    /    优先准星所指，重复使用可切换目标"));
        else Box(L+32,T+456,876,1,Line);
        Button(10,L+32,T+484,285,54,TEXT("保存进度    F5"));
        Button(11,L+327,T+484,285,54,TEXT("读取进度    F9"));
        Button(12,L+622,T+484,285,54,TEXT("集中可追打残骸"));
        Text(L+32,T+562,TEXT("切换地标时自动保存进度。驾驶中传送会连同挖掘机一起移动。"),14,Muted);
    }
    if (Now < Site->NoticeEnd)
    {
        Layer += 3;
        const float T = PC->bMenu ? Y+320 : H-196;
        Box(X-270,T,540,48,Ink);
        Text(X-250,T+10,Site->Notice,16,Gold,true);
    }
    return Layer+2;
}

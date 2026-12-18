#include "DemolitionCatalog.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonSerializer.h"
#include "Misc/FileHelper.h"
#include "Misc/SecureHash.h"
#include "Misc/PackageName.h"
#include "Engine/StaticMesh.h"

bool FAssetSpec::IsValidSpec() const
{
    if (TypeId.IsNone() || MaxHP < 1 || MinTier < 1 || MinTier > 4 ||
        ValueGold <= 0 || ValueGold > MAX_int64 / 400000000LL || ZoneWeights.IsEmpty() ||
        (!Parts.IsEmpty() && Parts.Num() != ZoneWeights.Num()) ||
        (!PartTransforms.IsEmpty() && PartTransforms.Num() != Parts.Num())) return false;
    int64 Sum = 0;
    for (int32 Weight : ZoneWeights)
    {
        if (Weight < 1) return false;
        Sum += Weight;
    }
    return Sum == 10000;
}

FString FAssetSpec::MaterialName() const
{
    if (Profile == "G") return MaterialSlots.Contains("CR") ? TEXT("水晶") : TEXT("玻璃");
    if (Profile == "W") return TEXT("木材");
    if (Profile == "M") return MaterialSlots.Contains("BR") || TypeId.ToString().StartsWith(TEXT("FC")) ? TEXT("铜器") : TEXT("金属");
    if (Profile == "C") return TEXT("陶瓷");
    return TEXT("石材");
}

FLinearColor FAssetSpec::Tint() const
{
    if (Profile == "G") return {0.18f,0.67f,0.86f};
    if (Profile == "W") return {0.54f,0.20f,0.055f};
    if (Profile == "M") return {0.86f,0.47f,0.14f};
    if (Profile == "C") return {0.22f,0.66f,0.51f};
    return {0.68f,0.61f,0.49f};
}

const FEquipmentSpec& UDemolitionCatalog::Tool(int32 Tier)
{
    static const TArray<FEquipmentSpec> Tools = []
    {
        TArray<FEquipmentSpec> Rows;
        auto Add = [&](FName Id, const TCHAR* Label, int32 Cost, int32 Damage, float Reach, float Radius,
                       float Impulse, float Cooldown, int32 Limit, FName Mode, FName Anim, float Heavy)
        {
            FEquipmentSpec& S = Rows.AddDefaulted_GetRef();
            S.ToolId = Id;
            S.Label = Label;
            S.Tier = Rows.Num();
            S.PriceGold = Cost;
            S.BaseDamage = Damage;
            S.ReachCm = Reach;
            S.RadiusCm = Radius;
            S.ImpulseKgCmPerS = Impulse;
            S.CooldownS = Cooldown;
            S.MaxTargets = Limit;
            S.SweepMode = Mode;
            S.Animation = Anim;
            S.HeavyMultiplier = Heavy;
        };
        Add("Fist",TEXT("拳头"),0,12,190,28,600,.30f,1,"Contact","Punch",1);
        Add("WoodenMallet",TEXT("木槌"),60,60,240,42,3000,.54f,2,"Arc","Swing",1);
        Add("IronSledgehammer",TEXT("铁锤"),600,180,290,60,14000,.86f,4,"Shock","Overhead",1.8f);
        Add("Excavator",TEXT("挖掘机"),6000,850,750,180,220000,1.50f,10,"ThreeTeeth","Scoop",1.5f);
        return Rows;
    }();
    check(Tier >= 1 && Tier <= 4);
    return Tools[Tier-1];
}

FString UDemolitionCatalog::Money(int64 Gold)
{
    FString S = LexToString(Gold * 10);
    for (int32 I = S.Len()-3; I > 0; I -= 3) S.InsertAt(I, TCHAR(','));
    return TEXT("$") + S;
}
FString UDemolitionCatalog::MapName(int32 Index)
{
    return Index == 1 ? TEXT("L_WhiteHouse") : Index == 2 ? TEXT("L_HallOfSupremeHarmony") : TEXT("L_BritishMuseum");
}
FString UDemolitionCatalog::MapCode(int32 Index) { return Index == 1 ? TEXT("WH") : Index == 2 ? TEXT("FC") : TEXT("BM"); }
FString UDemolitionCatalog::MapLabel(int32 Index) { return Index == 1 ? TEXT("白宫") : Index == 2 ? TEXT("太和殿") : TEXT("大英博物馆"); }
FString UDemolitionCatalog::PadLabel(int32 Index, int32 Map)
{
    static const TCHAR* Names[3][3] = {
        {TEXT("正门广场"), TEXT("大中庭与展厅"), TEXT("网壳作业平台")},
        {TEXT("南草坪正门"), TEXT("椭圆办公室与东厅"), TEXT("北门廊与屋顶")},
        {TEXT("太和殿广场"), TEXT("月台与宝座大厅"), TEXT("重檐作业平台")}
    };
    if (Map >= 0 && Map < 3 && Index >= 0 && Index < 3) return Names[Map][Index];
    return Index == 1 ? TEXT("室内大厅") : Index == 2 ? TEXT("高层平台") : TEXT("正门广场");
}
FString UDemolitionCatalog::SourceFile() { return FPaths::ProjectDir() / TEXT("docs/MODULE_CATALOG.json"); }

UDemolitionCatalog* UDemolitionCatalog::LoadCatalog(UObject* Owner)
{
    const TCHAR* Path = TEXT("/Game/Demolition/Data/DA_DemolitionCatalog.DA_DemolitionCatalog");
    if (FPackageName::DoesPackageExist(TEXT("/Game/Demolition/Data/DA_DemolitionCatalog")))
        if (auto* Baked = LoadObject<UDemolitionCatalog>(nullptr, Path)) return Baked;
    auto* Data = NewObject<UDemolitionCatalog>(Owner);
    return Data->ReadJson(SourceFile()) ? Data : nullptr;
}

static TSharedPtr<FJsonObject> ReadDocument(const FString& Path, FString& Text)
{
    TSharedPtr<FJsonObject> Root;
    if (!FFileHelper::LoadFileToString(Text, *Path) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Root)) return {};
    return Root;
}

bool UDemolitionCatalog::ReadJson(const FString& File)
{
    FString Raw;
    const auto Doc = ReadDocument(File, Raw);
    const TArray<TSharedPtr<FJsonValue>> *Types, *Gear;
    int32 Scale;
    FString DataVersion;
    if (!Doc || !Doc->TryGetStringField(TEXT("version"), DataVersion) ||
        !Doc->TryGetNumberField(TEXT("game_usd_per_gold"),Scale) || Scale != 10 ||
        !Doc->TryGetArrayField(TEXT("modules"), Types) || Types->Num() != 70 ||
        !Doc->TryGetArrayField(TEXT("equipment"), Gear) || Gear->Num() != 4) return false;

    TMap<FName,FAssetSpec> Rows;
    TArray<FEquipmentSpec> Tools;
    int64 Total = 0;
    int32 Count = 0;
    for (int32 T = 1; T <= 4; ++T)
    {
        const auto R = (*Gear)[T-1]->AsObject();
        const auto& S = Tool(T);
        if (!R || R->GetStringField(TEXT("id")) != S.ToolId.ToString() ||
            R->GetIntegerField(TEXT("tier")) != T || R->GetIntegerField(TEXT("damage")) != S.BaseDamage ||
            R->GetIntegerField(TEXT("price_gold")) != S.PriceGold || R->GetIntegerField(TEXT("price_usd")) != S.PriceGold*10) return false;
        if (R->GetIntegerField(TEXT("reach_cm")) != S.ReachCm ||
            R->GetIntegerField(TEXT("radius_cm")) != S.RadiusCm ||
            !FMath::IsNearlyEqual(float(R->GetNumberField(TEXT("cooldown_s"))),S.CooldownS)) return false;
        Tools.Add(S);
    }

    for (const auto& Value : *Types)
    {
        const auto R = Value->AsObject();
        if (!R) return false;
        FAssetSpec S;
        const FString Id = R->GetStringField(TEXT("id"));
        S.TypeId = FName(*Id);
        S.Label = R->GetStringField(TEXT("label"));
        S.Dimensions = R->GetStringField(TEXT("dimensions_m"));
        S.Note = R->GetStringField(TEXT("note"));
        S.Profile = FName(*R->GetStringField(TEXT("profile")));
        S.Count = R->GetIntegerField(TEXT("count"));
        S.MaxHP = R->GetIntegerField(TEXT("hp"));
        S.MinTier = R->GetIntegerField(TEXT("min_tier"));
        S.ValueGold = R->GetIntegerField(TEXT("gold"));
        for (const auto& M : R->GetArrayField(TEXT("materials"))) S.MaterialSlots.Emplace(*M->AsString());
        if (Id.Len() != 5 || !Id.Mid(3).IsNumeric() || S.Count < 1 || S.Count > 1052 ||
            S.Label.IsEmpty() || S.MaterialSlots.IsEmpty() || Rows.Contains(S.TypeId) ||
            R->GetIntegerField(TEXT("usd")) != S.ValueGold*10) return false;
        FString PartsJson;
        auto PartsDoc = ReadDocument(FPaths::ProjectDir()/TEXT("Exchange")/Id.Left(2)/Id/TEXT("parts.json"), PartsJson);
        if (!PartsDoc) return false;
        for (const auto& W : PartsDoc->GetArrayField(TEXT("zone_weight_bp"))) S.ZoneWeights.Add(int32(W->AsNumber()));
        if (!S.IsValidSpec() || S.ZoneWeights.Num() != PartsDoc->GetArrayField(TEXT("zones")).Num()) return false;
        Raw += PartsJson;
        Total += S.ValueGold * S.Count;
        Count += S.Count;
        Rows.Add(S.TypeId, MoveTemp(S));
    }
    if (Count != 1052 || Total != 193814) return false;
    Modules = MoveTemp(Rows);
    Equipment = MoveTemp(Tools);
    SourceHash = FMD5::HashAnsiString(*Raw);
    Version = DataVersion;
    return true;
}

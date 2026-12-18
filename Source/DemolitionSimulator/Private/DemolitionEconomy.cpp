#include "DemolitionEconomy.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/Crc.h"
#include "Misc/PackageName.h"

int64 UDemolitionEconomyComponent::TargetGold(int64 Gold, int32 D, int32 F)
{
    if (Gold <= 0 || Gold > MAX_int64 / 400000000LL) return 0;
    return Gold * FMath::Clamp(D,0,10000) * (30000LL + FMath::Clamp(F,0,10000)) / 400000000LL;
}

int32 UDemolitionEconomyComponent::Fragmentation(const TArray<int32>& Weights, const TArray<uint8>& Stages)
{
    if (Weights.Num() != Stages.Num()) return -1;
    int32 Total = 0;
    for (int32 I = 0; I < Stages.Num(); ++I)
    {
        if (Stages[I] > 2) return -1;
        Total += Weights[I] * Stages[I];
    }
    return Total / 2;
}

const FRootProgress& UDemolitionEconomyComponent::Progress(FName Id) const
{
    static const FRootProgress Empty;
    const auto* Found = Account ? Account->Entries.Find(Id) : nullptr;
    return Found ? *Found : Empty;
}

int64 UDemolitionEconomyComponent::ApplyProgress(FName Id, const FAssetSpec& Spec, int32 LostHP, const TArray<uint8>& Stages)
{
    check(IsInGameThread());
    if (!Account || Id.IsNone() || !Spec.IsValidSpec() || Fragmentation(Spec.ZoneWeights,Stages) < 0) return 0;
    FRootProgress Next = Progress(Id);
    if (Next.TypeId.IsNone())
    {
        Next.TypeId = Spec.TypeId;
        Next.Weights = Spec.ZoneWeights;
        Next.ZoneStage.Init(0, Stages.Num());
    }
    if (Next.TypeId != Spec.TypeId || Next.Weights != Spec.ZoneWeights) return 0;
    bool Changed = false;
    for (int32 I = 0; I < Stages.Num(); ++I)
    {
        if (Stages[I] <= Next.ZoneStage[I]) continue;
        Next.ZoneStage[I] = Stages[I];
        Changed = true;
    }
    LostHP = FMath::Clamp(LostHP, Next.LostHP, Spec.MaxHP);
    if (Next.LostHP == LostHP && !Changed) return 0;
    Next.LostHP = LostHP;
    Next.DamageBP = int32(10000LL * LostHP / Spec.MaxHP);
    Next.FractureBP = Fragmentation(Next.Weights,Next.ZoneStage);
    const int64 Delta = FMath::Max<int64>(0, TargetGold(Spec.ValueGold,Next.DamageBP,Next.FractureBP) - Next.PaidGold);
    if (Account->WalletGold > MAX_int64 - Delta) return 0;
    Next.PaidGold += Delta;
    Next.Revision = ++Account->CommitSeq;
    Account->Entries.Add(Id,MoveTemp(Next));
    Account->WalletGold += Delta;
    if (Delta) OnPayout.Broadcast(Id, Delta);
    return Delta;
}

bool UDemolitionEconomyComponent::Purchase(int32 Tier)
{
    check(IsInGameThread());
    if (!Account || Tier < 2 || Tier > 4 || Account->Owns(Tier) || !Account->Owns(Tier-1)) return false;
    const int64 Cost = UDemolitionCatalog::Tool(Tier).PriceGold;
    if (Account->WalletGold < Cost) return false;
    Account->WalletGold -= Cost;
    Account->OwnedMask |= 1 << (Tier-1);
    ++Account->CommitSeq;
    return true;
}

bool UDemolitionEconomyComponent::Select(int32 Tier)
{
    if (!Account || Tier > 3 || !Account->Owns(Tier)) return false;
    if (Account->SelectedHandTool != Tier)
    {
        Account->SelectedHandTool = Tier;
        ++Account->CommitSeq;
    }
    return true;
}

bool UDemolitionSaveGame::Validate(const UDemolitionCatalog& Catalog) const
{
    if (VisualQuality>2 || !FMath::IsWithinInclusive(MouseSensitivity,.2f,3.f) ||
        !FMath::IsWithinInclusive(MasterVolume,0.f,1.f) || !FMath::IsWithinInclusive(DestructionVolume,0.f,1.f) ||
        !FMath::IsWithinInclusive(VehicleVolume,0.f,1.f)) return false;
    if (SchemaVersion != 3 || !RunId.IsValid() || CatalogHash != Catalog.SourceHash || CommitSeq < 0 ||
        CurrentMap < 0 || CurrentMap > 2 || SpawnPad < 0 || SpawnPad > 2 || SelectedHandTool > 3 ||
        !Owns(SelectedHandTool) || OwnedMask < 1 || OwnedMask > 15 || (OwnedMask & (OwnedMask+1)) != 0) return false;
    int64 Total = 0;
    for (const auto& Pair : Entries)
    {
        const FRootProgress& P = Pair.Value;
        const auto* Base = Catalog.Modules.Find(P.TypeId);
        if (!Base || Pair.Key.IsNone() || P.Revision < 1 || P.Revision > CommitSeq) return false;
        FAssetSpec Spec = *Base;
        // The placed variant can have a different number of fracture zones.
        Spec.Parts.Reset();
        Spec.PartTransforms.Reset();
        Spec.ZoneWeights = P.Weights;
        if (!Spec.IsValidSpec() || P.LostHP < 0 || P.LostHP > Spec.MaxHP ||
            P.DamageBP != 10000LL * P.LostHP / Spec.MaxHP || P.FractureBP < 0 ||
            P.FractureBP != UDemolitionEconomyComponent::Fragmentation(P.Weights,P.ZoneStage) ||
            P.PaidGold != UDemolitionEconomyComponent::TargetGold(Spec.ValueGold,P.DamageBP,P.FractureBP)) return false;
        Total += P.PaidGold;
    }
    for (int32 T = 2; T <= 4; ++T) if (Owns(T)) Total -= UDemolitionCatalog::Tool(T).PriceGold;
    return WalletGold >= 0 && Total == WalletGold;
}

FString UDemolitionSaveSubsystem::MapPackage(int32 Index) const
{
    return TEXT("/Game/Demolition/Maps/") + UDemolitionCatalog::MapName(Index);
}

void UDemolitionSaveSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
    Super::Initialize(Collection);
    bPreview = FParse::Param(FCommandLine::Get(),TEXT("DemolitionSmoke")) ||
               FParse::Param(FCommandLine::Get(),TEXT("DemolitionPractice"));
    FString Prefix = bPreview ? TEXT("DS_Phase3_") : TEXT("DS_Career_");
    if (FParse::Param(FCommandLine::Get(),TEXT("DemolitionSmoke"))) Prefix = TEXT("DS_Smoke_") + FGuid::NewGuid().ToString();
    if (FParse::Param(FCommandLine::Get(),TEXT("DemolitionFormalCheck")) ||
        FParse::Param(FCommandLine::Get(),TEXT("UpgradeA")) ||
        FParse::Param(FCommandLine::Get(),TEXT("UpgradeB")) ||
        FParse::Param(FCommandLine::Get(),TEXT("UpgradeBWindow")) ||
        FParse::Param(FCommandLine::Get(),TEXT("DemolitionPhase5"))) Prefix = TEXT("DS_Audit_") + FGuid::NewGuid().ToString();
    if (FParse::Param(FCommandLine::Get(),TEXT("DemolitionTrailer"))) Prefix = TEXT("DS_Trailer_") + FGuid::NewGuid().ToString();
    Open(Prefix, UDemolitionCatalog::LoadCatalog(this));
}

void UDemolitionSaveSubsystem::Deinitialize()
{
    if (SlotPrefix.StartsWith(TEXT("DS_Smoke_")) || SlotPrefix.StartsWith(TEXT("DS_Audit_")) ||
        SlotPrefix.StartsWith(TEXT("DS_Trailer_")))
    {
        for (int32 I = 0; I < 2; ++I) UGameplayStatics::DeleteGameInSlot(SlotPrefix+LexToString(I),0);
    }
    else if (State && !bReadOnly && State->CommitSeq > 0) SaveNow();
    Super::Deinitialize();
}

bool UDemolitionSaveSubsystem::Open(const FString& Prefix, UDemolitionCatalog* Data)
{
    SlotPrefix = Prefix;
    Catalog = Data;
    ActiveSlot = -1;
    bReadOnly = false;
    Status.Reset();
    if (!Catalog)
    {
        UE_LOG(LogTemp,Error,TEXT("Demolition catalog validation failed"));
        return false;
    }
    if (LoadLatest()) return true;
    bReadOnly = UGameplayStatics::DoesSaveGameExist(Prefix+TEXT("0"),0) || UGameplayStatics::DoesSaveGameExist(Prefix+TEXT("1"),0);
    State = NewObject<UDemolitionSaveGame>(this);
    State->CatalogHash = Data->SourceHash;
    State->RunId = FGuid::NewGuid();
    if (bReadOnly) Status = TEXT("存档损坏或目录已变更，已保护原档，本次无法写入");
    return !bReadOnly;
}

// The checksum covers the entire UE save stream, including the class header.
UDemolitionSaveGame* UDemolitionSaveSubsystem::ReadSlot(int32 Slot) const
{
    TArray<uint8> Bytes;
    const FString Name = SlotPrefix + LexToString(Slot);
    if (!UGameplayStatics::DoesSaveGameExist(Name,0) ||
        !UGameplayStatics::LoadDataFromSlot(Bytes,Name,0) || Bytes.Num() < 8) return nullptr;
    uint32 Checksum;
    FMemory::Memcpy(&Checksum,Bytes.GetData()+Bytes.Num()-sizeof(uint32),sizeof(uint32));
    Bytes.SetNum(Bytes.Num()-sizeof(uint32),EAllowShrinking::No);
    if (Checksum != FCrc::MemCrc32(Bytes.GetData(),Bytes.Num())) return nullptr;
    auto* Loaded = Cast<UDemolitionSaveGame>(UGameplayStatics::LoadGameFromMemory(Bytes));
    return Loaded && Loaded->Validate(*Catalog) ? Loaded : nullptr;
}

bool UDemolitionSaveSubsystem::LoadLatest()
{
    if (!Catalog) return false;
    auto* A = ReadSlot(0);
    auto* B = ReadSlot(1);
    if (!A && !B) return false;
    ActiveSlot = B && (!A || B->CommitSeq > A->CommitSeq) ? 1 : 0;
    State = ActiveSlot ? B : A;
    bReadOnly = false;
    Status = ((!A && UGameplayStatics::DoesSaveGameExist(SlotPrefix+TEXT("0"),0)) ||
              (!B && UGameplayStatics::DoesSaveGameExist(SlotPrefix+TEXT("1"),0))) ?
              TEXT("已跳过损坏的存档，恢复上一份有效进度") : TEXT("已载入上次进度");
    return true;
}

bool UDemolitionSaveSubsystem::SaveNow()
{
    check(IsInGameThread());
    if (!State || bReadOnly || !Catalog || !State->Validate(*Catalog)) return false;
    const int32 Slot = ActiveSlot == 0 ? 1 : 0;
    TArray<uint8> Bytes;
    ++State->CommitSeq;
    if (!UGameplayStatics::SaveGameToMemory(State,Bytes)) return false;
    const uint32 Checksum = FCrc::MemCrc32(Bytes.GetData(),Bytes.Num());
    Bytes.Append(reinterpret_cast<const uint8*>(&Checksum),sizeof(Checksum));
    if (!UGameplayStatics::SaveDataToSlot(Bytes,SlotPrefix+LexToString(Slot),0)) return false;
    const auto* Verify = ReadSlot(Slot);
    if (!Verify || Verify->RunId != State->RunId || Verify->CommitSeq != State->CommitSeq) return false;
    ActiveSlot = Slot;
    return true;
}

// Within CreateMasterMaterial, using the same public instance parameters and slot paths as v1.
const bool Water=PackagePath.EndsWith(TEXT("/M_Water"));
const bool Coat=PackagePath.EndsWith(TEXT("/M_Coat"));
const bool Spray=PackagePath.EndsWith(TEXT("/M_Leaf"));
M->SetShadingModel(Coat ? MSM_ClearCoat : MSM_DefaultLit);
M->SetUsageByFlag(MATUSAGE_InstancedStaticMeshes,true);
if (Spray)
{
    M->BlendMode=BLEND_Masked;
    M->TwoSided=true;
    M->OpacityMaskClipValue=.37f;
}
if (bGlass) M->bScreenSpaceReflections=true;
using Node=UMaterialExpression;
using Pair=TPair<FName,Node*>;
auto Calc=[&](const TCHAR* Title,const TCHAR* Expr,ECustomMaterialOutputType Type,int X,int Y,
              std::initializer_list<Pair> Inputs)
{
    auto* V=CastChecked<UMaterialExpressionCustom>(Edit::CreateMaterialExpression(M,UMaterialExpressionCustom::StaticClass(),X,Y));
    V->Description=Title;
    V->OutputType=Type;
    V->Code=Expr;
    V->Inputs.Reset();
    for (const Pair& P : Inputs)
    {
        auto& Pin=V->Inputs.AddDefaulted_GetRef();
        Pin.InputName=P.Key;
        Pin.Input.Connect(0,P.Value);
    }
    return V;
};
auto Map=[&](FName Name,const FString& Id,EMaterialSamplerType Type,int Y,Node* Coords)
{
    const FString Path=TEXT("/Game/Demolition/Landmarks/Textures/")+Id+TEXT(".")+Id;
    auto* T=Texture(Name,*Path,Type,Y);
    T->Coordinates.Connect(0,Coords);
    return T;
};
bool Bound=true;
auto Put=[&](EMaterialProperty Id,Node* V,const TCHAR* Slot=TEXT(""))
{
    Bound &= Edit::ConnectMaterialProperty(V,Slot,Id);
};
auto* WorldPos=Edit::CreateMaterialExpression(M,UMaterialExpressionWorldPosition::StaticClass(),-2190,-820);
auto* Eye=Edit::CreateMaterialExpression(M,UMaterialExpressionCameraPositionWS::StaticClass(),-2190,150);
auto* Near=Calc(TEXT("Full detail to 80 cm, fade by 7 m"),TEXT("return 1-smoothstep(80.,700.,length(eyeP-wp));"),CMOT_Float1,-1790,470,{{"wp",WorldPos},{"eyeP",Eye}});
auto* Wear=Scalar("Damage",0,-100);
auto* Flash=Scalar("HitFlash",0,10);
auto* Glow=Scalar("Glow",0,1090);
auto* Mask=Texture("DetailMask",*Packed->GetPathName(),SAMPLERTYPE_Masks,950);
auto* Relief=Scalar("Relief",0,1180);
auto* Dirt=Scalar("Weather",1,1260);
auto* Mow=Scalar("Mown",0,1340);
auto* Glaze=Scalar("TileVariation",0,1420);
auto* U1=Calc(TEXT("Weather 6.7 m"),TEXT("return (wp.xy+wp.z*float2(.35,.76))/670.;"),CMOT_Float2,-1860,-1000,{{"wp",WorldPos}});
auto* U2=Calc(TEXT("Weather 29 m, rotated"),TEXT("return (wp.yx*float2(-1.,1.)+wp.z*float2(.81,.17))/2900.+.41;"),CMOT_Float2,-1860,-730,{{"wp",WorldPos}});
auto* A1=Map("MacroA",TEXT("T_Macro_Variation"),SAMPLERTYPE_Masks,-1240,U1);
auto* A2=Map("MacroB",TEXT("T_Macro_Variation"),SAMPLERTYPE_Masks,-950,U2);
auto* Variation=Calc(TEXT("Exposure, rain, mowing bands, kiln variation"),TEXT(
    "float3 d=(a1.rgb-.5)*.65+(a2.rgb-.5)*.76;"
    "float up=saturate(Parameters.TangentToWorld[2].z);"
    "float band=tanh(3.*sin(wp.y*.0096+wp.x*.0045));"
    "float2 cell=floor(wp.xy/float2(34.,20.));"
    "float kiln=frac(52.982*frac(dot(cell,float2(.06711056,.00583715))))-.5;"
    "return float3(d.r*.36+d.g*.16+.044*up,d.b*.14,d.g*.22+up*.021)*amt+float3(band*.14*mow+kiln*.13*tile,kiln*.067*tile,kiln*.10*tile);"),
    CMOT_Float3,-530,-1060,{{"a1",A1},{"a2",A2},{"wp",WorldPos},{"amt",Dirt},{"mow",Mow},{"tile",Glaze}});
auto* Paint=Calc(TEXT("Pigment, mineral dirt, recessed damage and hit flash"),TEXT(
    "float2 p=tc*9; float2 q=frac(p+.14*sin(p.yx*3.1)+.04*sin(p.yx*12.7));"
    "float edge=min(min(q.x,1-q.x),min(q.y,1-q.y)); float crack=(1-smoothstep(.004,.024,edge))*saturate(wear*2);"
    "float3 oxide=1+v.x+v.y*float3(.86,.10,-1.0);"
    "return lerp(max(0.,bc*rgb*oxide*(1-.83*crack)*lerp(.47,1.,pack.r)),float3(1,1,1),saturate(flash));"),
    CMOT_Float3,-250,-640,{{"tc",UV},{"wear",Wear},{"flash",Flash},{"bc",BC},{"rgb",Color},{"v",Variation},{"pack",ORM}});
Node* BaseN=Normal;
Node* Emissive=Calc(TEXT("Lamps and incision glints"),TEXT("return albedo*(power+lift*saturate(dm.r));"),CMOT_Float3,-280,870,
    {{"albedo",BC},{"power",Glow},{"lift",Relief},{"dm",Mask}});
Node* Albedo=Paint;
Node* Rough=nullptr;
if (bGlass)
{
    auto* Angle=CastChecked<UMaterialExpressionFresnel>(Edit::CreateMaterialExpression(M,UMaterialExpressionFresnel::StaticClass(),-730,1640));
    Angle->Exponent=5;
    Angle->BaseReflectFraction=.042f;
    auto* Alpha=Scalar("Opacity",.12f,1560);
    Put(MP_Specular,Scalar("Specular",.62f,1780));
    if (Water)
    {
        auto* Time=Edit::CreateMaterialExpression(M,UMaterialExpressionTime::StaticClass(),-2120,2100);
        auto* W1=Calc(TEXT("Long waves"),TEXT("return wp.xy/157.+t*float2(.037,.061);"),CMOT_Float2,-1640,1860,{{"wp",WorldPos},{"t",Time}});
        auto* W2=Calc(TEXT("Cross ripples"),TEXT("return wp.yx/93.+t*float2(-.064,.029);"),CMOT_Float2,-1640,2140,{{"wp",WorldPos},{"t",Time}});
        Normal->Coordinates.Connect(0,W1);
        auto* Ripple=Map("CrossWave",TEXT("T_WATER_N"),SAMPLERTYPE_Normal,2210,W2);
        BaseN=Calc(TEXT("Intersecting water normals"),TEXT("return normalize(float3((na.xy+nb.yx)*1.45,1));"),CMOT_Float3,-440,1940,{{"na",Normal},{"nb",Ripple}});
        auto* Foam=Calc(TEXT("Aerated rim and impact rings"),TEXT(
            "float2 p=float2(wp.x-(wp.x<0?-3590.:north),wp.y);float d=length(p)/(wp.x<0?1.:.71);"
            "return saturate((smoothstep(291.,317.,d)+.68*exp(-abs(d-135.)*.047))*(.47+3.2*abs(n0.x+n1.y)+.18*sin(d*.42-t*4)));"),
            CMOT_Float1,-610,2440,{{"wp",WorldPos},{"t",Time},{"n0",Normal},{"n1",Ripple},{"north",Scalar("NorthPoolX",3800.f,2380)}});
        Albedo=Calc(TEXT("Basin absorption"),TEXT("return lerp(c*float3(.52,.86,.93),float3(.64,.85,.83),f);"),CMOT_Float3,-225,2150,{{"c",Paint},{"f",Foam}});
        Put(MP_Opacity,Calc(TEXT("Water transmission"),TEXT("return saturate(o+.46*fr+.38*f);"),CMOT_Float1,-185,2340,{{"o",Alpha},{"fr",Angle},{"f",Foam}}));
        Rough=Calc(TEXT("Capillary sheen"),TEXT("return .068+.24*f;"),CMOT_Float1,-160,2590,{{"f",Foam}});
    }
    else
    {
        Albedo=Calc(TEXT("Green edge absorption"),TEXT("return lerp(c*.54,float3(.026,.24,.21),saturate(fr*1.6));"),CMOT_Float3,-160,1450,{{"c",Paint},{"fr",Angle}});
        Put(MP_Opacity,Calc(TEXT("Dielectric Fresnel transmission"),TEXT("return saturate(o+(.84-o)*fr+.15*cr);"),CMOT_Float1,-195,1690,{{"o",Alpha},{"fr",Angle},{"cr",Wear}}));
        Rough=Calc(TEXT("Polished glazing"),TEXT("return .035+.05*pack.g+.12*cr;"),CMOT_Float1,-230,1960,{{"pack",ORM},{"cr",Wear}});
    }
}
else
{
    auto* U3=Calc(TEXT("Micro tiling"),TEXT("return uv*tiles;"),CMOT_Float2,-1580,470,{{"uv",UV},{"tiles",Scalar("MicroTiling",12,640)}});
    auto* FineN=Map("MicroNormal",TEXT("T_Detail_Stone_N"),SAMPLERTYPE_Normal,320,U3);
    auto* FineR=Map("MicroRoughness",TEXT("T_Detail_Stone_R"),SAMPLERTYPE_Masks,600,U3);
    auto* Strength=Scalar("MicroStrength",.55f,750);
    BaseN=Calc(TEXT("BlendAngleCorrectedNormals / reoriented tangent detail"),TEXT(
        "float3 t=normalize(baseN)+float3(0,0,1);float3 u=normalize(float3(-detailN.xy*falloff*amount,max(.1,detailN.z)));"
        "return normalize(t*dot(t,u)-u*t.z);"),CMOT_Float3,-230,90,{{"baseN",Normal},{"detailN",FineN},{"falloff",Near},{"amount",Strength}});
    Rough=Calc(TEXT("Microsurface roughness"),TEXT("return clamp(pack.g+v.z+(fine.r-.5)*.37*falloff*amount+offset,.055,.98);"),
        CMOT_Float1,-200,350,{{"pack",ORM},{"v",Variation},{"fine",FineR},{"falloff",Near},{"amount",Strength},{"offset",Scalar("RoughOffset",0,820)}});
    Put(MP_AmbientOcclusion,Calc(TEXT("Cavity AO"),TEXT("return max(.12,pack.r*pack.r);"),CMOT_Float1,-230,570,{{"pack",ORM}}));
    Put(MP_Metallic,ORM,TEXT("B"));
    if (Coat)
    {
        Put(MP_CustomData0,Scalar("ClearCoat",.47f,1510));
        Put(MP_CustomData1,Calc(TEXT("Polish and glaze"),TEXT("return clamp(.046+.24*r,.06,.23);"),CMOT_Float1,-170,1230,{{"r",Rough}}));
    }
    if (Spray) Put(MP_OpacityMask,BC,TEXT("A"));
}
Put(MP_BaseColor,Albedo);
Put(MP_Normal,BaseN);
Put(MP_Roughness,Rough);
Put(MP_EmissiveColor,Emissive);
if (!Bound || !A1->Texture || !A2->Texture) return nullptr;
M->PostEditChange();
const auto Diagnostics=Edit::RecompileMaterial(M);
for (const auto& Message : Diagnostics) UE_LOG(LogTemp,Error,TEXT("DSB_MATERIAL %s: %s"),*PackagePath,*Message);
return Diagnostics.IsEmpty() ? M : nullptr;

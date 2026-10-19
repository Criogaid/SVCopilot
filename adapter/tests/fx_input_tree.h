/* Diagnostic fixed FX input tree for the audited build131585 BODY only.
 * This is borrowed call-local storage, never a native heap owner. Fixed
 * Identifier references are independently owned and released after invocation.
 * Include after sv_layout.h and define FX_TREE_INTERN / FX_TREE_RELEASE. */
#ifndef SV_PROBE_FX_INPUT_TREE_H
#define SV_PROBE_FX_INPUT_TREE_H
#include <string.h>

enum { FX_TREE_FIELDS=26, FX_TREE_NODES=10, FX_TREE_CAPACITY=5, FX_TREE_KEYS=35 };
#define FX_TREE_ALL_FIELDS ((UINT32_C(1)<<FX_TREE_FIELDS)-1)
typedef struct {
    SvThunkRawWrapper nodes[FX_TREE_NODES];
    SvThunkEntry entries[FX_TREE_NODES][FX_TREE_CAPACITY];
    uintptr_t keys[FX_TREE_KEYS];
    unsigned created,released;
} FxInputTree;

static void fx_tree_clear(FxInputTree* tree) {
    for(unsigned i=tree->created;i>0;i--) {
        FX_TREE_RELEASE(&tree->keys[i-1]);
        tree->released++;
    }
}
static bool fx_tree_entry(FxInputTree* tree,int node,const char* name,SvThunkVar value) {
    if(node<0 || node>=FX_TREE_NODES || tree->nodes[node].count>=FX_TREE_CAPACITY || tree->created>=FX_TREE_KEYS)return false;
    uintptr_t key=FX_TREE_INTERN(name);
    if(!key)return false;
    tree->keys[tree->created++]=key;
    tree->entries[node][tree->nodes[node].count++]=(SvThunkEntry){key,value.tag,value.value};
    return true;
}
static bool fx_tree_build(FxInputTree* tree,const double values[FX_TREE_FIELDS],uint32_t mask) {
    static const struct {int node;const char* key;} leaves[FX_TREE_FIELDS]={
        {1,"enabled"},{1,"positionX"},{1,"positionY"},{1,"size"},{1,"reflectionGain"},
        {2,"enabled"},{6,"freq"},{6,"gain"},{6,"q"},{7,"freq"},{7,"gain"},{7,"q"},
        {8,"freq"},{8,"gain"},{8,"q"},{9,"freq"},{9,"gain"},{3,"enabled"},
        {3,"attack"},{3,"ratio"},{3,"threshold"},{4,"enabled"},{4,"type"},
        {4,"preDelay"},{4,"decay"},{4,"dryWet"}
    };
    static const struct {int node,parent;const char* key;} edges[]={
        {9,2,"lowShelf"},{8,5,"3"},{7,5,"2"},{6,5,"1"},{5,2,"filters"},
        {4,0,"reverb"},{3,0,"compressor"},{2,0,"eq"},{1,0,"room"}
    };
    memset(tree,0,sizeof(*tree));
    if(mask&~FX_TREE_ALL_FIELDS)return false;
    for(int i=0;i<FX_TREE_NODES;i++)
        tree->nodes[i]=(SvThunkRawWrapper){SV_VA_WRAPPER_VT,0,(uintptr_t)tree->entries[i],FX_TREE_CAPACITY,0};
    for(int i=0;i<FX_TREE_FIELDS;i++) {
        if(!(mask&(UINT32_C(1)<<i)))continue;
        SvThunkVar value={0};
        if(i==0||i==5||i==17||i==21) {
            value.tag=SV_THUNK_TAG_BOOL;value.value=values[i]!=0;
        } else if(i==22) {
            value.tag=SV_THUNK_TAG_NUMBER;value.value=(uint32_t)(int32_t)values[i];
        } else {
            value.tag=SV_THUNK_TAG_DOUBLE;memcpy(&value.value,&values[i],sizeof(double));
        }
        if(!fx_tree_entry(tree,leaves[i].node,leaves[i].key,value))return false;
    }
    for(size_t i=0;i<sizeof(edges)/sizeof(edges[0]);i++) {
        const int node=edges[i].node;
        if(tree->nodes[node].count && !fx_tree_entry(tree,edges[i].parent,edges[i].key,
                (SvThunkVar){SV_THUNK_TAG_OBJECT,(uintptr_t)&tree->nodes[node]}))return false;
    }
    return true;
}
#endif

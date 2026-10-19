/* Own-process graph/Identifier failure cleanup test. Not host ABI proof. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "sv_layout.h"
static unsigned calls,live_keys,fail_at,failures;
#define CHECK(value) do{if(!(value)){fprintf(stderr,"FAIL line%d: %s\n",__LINE__,#value);failures++;}}while(0)
static uintptr_t intern_key(const char* text) {
    calls++;if(calls==fail_at)return 0;
    size_t n=strlen(text)+1;char* copy=malloc(n);if(!copy)return 0;
    memcpy(copy,text,n);live_keys++;return (uintptr_t)copy;
}
static void release_key(uintptr_t* key) {CHECK(*key!=0);if(*key){free((void*)*key);*key=0;live_keys--;}}
#define FX_TREE_INTERN(name) intern_key(name)
#define FX_TREE_RELEASE(key) release_key(key)
#include "fx_input_tree.h"
static const SvThunkEntry* find(const FxInputTree* tree,int node,const char* name) {
    for(int i=0;i<tree->nodes[node].count;i++)if(!strcmp((char*)tree->entries[node][i].id,name))return &tree->entries[node][i];
    return NULL;
}
static int node_for(const FxInputTree* tree,const SvThunkEntry* entry) {
    if(!entry||entry->tag!=SV_THUNK_TAG_OBJECT)return -1;
    for(int i=0;i<FX_TREE_NODES;i++)if(entry->value==(uintptr_t)&tree->nodes[i])return i;
    return -1;
}
int main(void) {
    FxInputTree tree;double values[FX_TREE_FIELDS];
    for(int i=0;i<FX_TREE_FIELDS;i++)values[i]=(double)i+0.125;
    values[0]=values[5]=values[17]=values[21]=1;values[22]=2;
    calls=live_keys=fail_at=0;CHECK(fx_tree_build(&tree,values,FX_TREE_ALL_FIELDS));
    CHECK(tree.created==35&&live_keys==35&&tree.nodes[0].count==4);
    CHECK(node_for(&tree,find(&tree,0,"eq"))==2);
    CHECK(node_for(&tree,find(&tree,2,"filters"))==5);
    for(int k=1;k<=3;k++) {char key[2]={(char)('0'+k),0};int node=node_for(&tree,find(&tree,5,key));CHECK(node==5+k);CHECK(tree.nodes[node].count==3);}
    CHECK(find(&tree,0,"postRoomEq")==NULL&&find(&tree,4,"dryWetRatio")==NULL);
    CHECK(find(&tree,4,"type")->tag==SV_THUNK_TAG_NUMBER&&find(&tree,4,"type")->value==2);
    CHECK(find(&tree,1,"enabled")->tag==SV_THUNK_TAG_BOOL);
    double actual=0;memcpy(&actual,&find(&tree,9,"freq")->value,8);CHECK(actual==values[15]);
    fx_tree_clear(&tree);CHECK(live_keys==0&&tree.released==35);
    for(int field=0;field<FX_TREE_FIELDS;field++) {
        calls=live_keys=fail_at=0;CHECK(fx_tree_build(&tree,values,UINT32_C(1)<<field));
        unsigned scalar=0;
        for(int n=0;n<FX_TREE_NODES;n++)for(int i=0;i<tree.nodes[n].count;i++)scalar+=tree.entries[n][i].tag!=SV_THUNK_TAG_OBJECT;
        CHECK(scalar==1&&tree.nodes[0].count==1);fx_tree_clear(&tree);CHECK(live_keys==0&&tree.created==tree.released);
    }
    for(unsigned fail=1;fail<=35;fail++) {
        calls=live_keys=0;fail_at=fail;CHECK(!fx_tree_build(&tree,values,FX_TREE_ALL_FIELDS));
        CHECK(tree.created==fail-1&&live_keys==fail-1);fx_tree_clear(&tree);CHECK(live_keys==0&&tree.released==fail-1);
    }
    fail_at=calls=0;CHECK(fx_tree_build(&tree,values,0));CHECK(tree.created==0&&tree.nodes[0].count==0);fx_tree_clear(&tree);
    CHECK(!fx_tree_build(&tree,values,UINT32_C(1)<<26));CHECK(tree.created==0);
    printf("FX fixed tree:26 single fields,35 partial failures,full/empty/invalid masks; failures=%u\n",failures);
    return failures?1:0;
}

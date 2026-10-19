/* Actual offline model; its capacity is not proof of native limits. */
#include "sv_sdk.h"
#include "sv_mock.h"
#include <assert.h>
#include <math.h>
#include <stdlib.h>
#include <stdio.h>

int main(void) {
    static const struct { const char* type; double lo,hi; } cases[]={
        {"pitchDelta",-1200,1200},{"vibratoEnv",0,2},{"loudness",-48,24},
        {"tension",-2,2},{"breathiness",-2,2},{"voicing",0,1},{"gender",-2,2},
        {"toneShift",-800,800},{"mouthOpening",-1,1},{"vocalMode_Soft",-150,150},{"rapIntonation",0,1}
    };
    assert(sv_automation_add_point(NULL,0,0)==SV_ERR_NULL_PTR);
    assert(sv_automation_remove_point(NULL,0)==SV_ERR_NULL_PTR);
    for(size_t i=0;i<sizeof(cases)/sizeof(cases[0]);i++){
        sv_automation_t* curve=sv_mock_create_automation(cases[i].type);assert(curve);
        assert(sv_automation_add_point(curve,10,cases[i].hi)==SV_OK);
        assert(sv_automation_add_point(curve,-20,cases[i].lo)==SV_OK);
        assert(sv_automation_add_point(curve,10,(cases[i].lo+cases[i].hi)/2)==SV_OK);
        assert(sv_automation_get_points_count(curve)==2);
        sv_auto_point_t point;assert(sv_automation_get_point(curve,0,&point)==SV_OK&&point.blick==-20&&point.value==cases[i].lo);
        assert(sv_automation_add_point(curve,10,NAN)==SV_ERR_INVALID_ARG);
        assert(sv_automation_add_point(curve,10,INFINITY)==SV_ERR_INVALID_ARG);
        assert(sv_automation_add_point(curve,10,nextafter(cases[i].hi,INFINITY))==SV_ERR_INVALID_ARG);
        assert(sv_automation_add_point(curve,10,nextafter(cases[i].lo,-INFINITY))==SV_ERR_INVALID_ARG);
        assert(sv_automation_get_points_count(curve)==2);
        assert(sv_automation_remove_point(curve,-1)==SV_ERR_INVALID_ARG);
        assert(sv_automation_remove_point(curve,2)==SV_ERR_OUT_OF_RANGE);
        assert(sv_automation_remove_point(curve,0)==SV_OK);
        assert(sv_automation_get_point(curve,0,&point)==SV_OK&&point.blick==10);
        assert(sv_automation_remove_point(curve,0)==SV_OK);
        assert(sv_automation_remove_point(curve,0)==SV_ERR_OUT_OF_RANGE);
        free(curve);
    }
    sv_automation_t* curve=sv_mock_create_automation("mouthOpening");
    assert(sv_automation_add_point(curve,INT64_C(9007199254740993),0.1)==SV_OK);
    sv_auto_point_t point;assert(sv_automation_get_point(curve,0,&point)==SV_OK);
    assert(point.blick==INT64_C(9007199254740993)&&point.value==(double)(float)0.1);
    for(int i=0;i<511;i++)assert(sv_automation_add_point(curve,i,0.2)==SV_OK);
    assert(sv_automation_add_point(curve,0,0.3)==SV_OK); /* update even at mock capacity */
    assert(sv_automation_get_points_count(curve)==512);
    free(curve);
    puts("Automation actual mock domains/order/upsert/remove/capacity: passed");
    return 0;
}

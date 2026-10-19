/* Real mock assignment/validation, especially same-name descriptor changes. */
#include "sv_sdk.h"
#include "sv_mock.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
int main(void) {
    sv_mock_reset();
    sv_group_ref_t* ref=sv_mock_create_group_ref(sv_mock_create_group("Database"));
    sv_track_t* track=sv_mock_create_track("Track");
    assert(ref&&track&&sv_track_add_main_group_ref(track)>=0);
    sv_database_desc_t source={.name="Known binding",.language="ja-JP",.phoneset="jp",
        .language_override="en-US",.phoneset_override="en",.backend="SVR3",.version="-1"},read;
    assert(sv_group_ref_set_database(ref,&source)==SV_OK);
    assert(sv_group_ref_get_database(ref,&read)==SV_OK&&!memcmp(&read,&source,sizeof(read)));
    source.version[0]='9';strcpy(source.language_override,"zh-CN");strcpy(source.phoneset_override,"xsampa");
    assert(sv_group_ref_set_database(ref,&source)==SV_OK);
    assert(sv_group_ref_get_database(ref,&read)==SV_OK&&!memcmp(&read,&source,sizeof(read)));
    assert(sv_track_set_database(track,&source)==SV_OK);
    assert(sv_track_get_database(track,&read)==SV_OK&&!memcmp(&read,&source,sizeof(read)));
    sv_database_desc_t malformed=source;
    char* fields[]={malformed.name,malformed.language,malformed.phoneset,malformed.language_override,
        malformed.phoneset_override,malformed.backend,malformed.version};
    size_t sizes[]={sizeof(malformed.name),sizeof(malformed.language),sizeof(malformed.phoneset),sizeof(malformed.language_override),
        sizeof(malformed.phoneset_override),sizeof(malformed.backend),sizeof(malformed.version)};
    for(int i=0;i<7;i++) {
        malformed=source;memset(fields[i],'x',sizes[i]);
        assert(sv_group_ref_set_database(ref,&malformed)==SV_ERR_INVALID_ARG);
        malformed=source;fields[i][0]=(char)0xff;fields[i][1]=0;
        assert(sv_track_set_database(track,&malformed)==SV_ERR_INVALID_ARG);
        assert(sv_group_ref_get_database(ref,&read)==SV_OK&&!memcmp(&read,&source,sizeof(read)));
        assert(sv_track_get_database(track,&read)==SV_OK&&!memcmp(&read,&source,sizeof(read)));
    }
    malformed=source;malformed.name[0]=0;
    assert(sv_group_ref_set_database(ref,&malformed)==SV_ERR_INVALID_ARG);
    assert(sv_group_ref_set_database(NULL,&source)==SV_ERR_NULL_PTR);
    assert(sv_track_set_database(track,NULL)==SV_ERR_NULL_PTR);
    sv_mock_reset();puts("Database mock caller contract: passed");return 0;
}

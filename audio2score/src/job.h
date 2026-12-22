#ifndef AUDIO2SCORE_JOB_H
#define AUDIO2SCORE_JOB_H

#include "dialog.h"

bool prepare_worker(uintptr_t base, Analyze worker);
void submit_selection(Confirmation *confirmation, Settings *settings);

#endif

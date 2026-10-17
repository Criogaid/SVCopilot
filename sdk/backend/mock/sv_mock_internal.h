#ifndef SV_MOCK_INTERNAL_H
#define SV_MOCK_INTERNAL_H
/* Invalidates bridge object pointers when the allocation registry is replaced. */
unsigned long long sv_mock_generation(void);
#endif

/* Host juce::String ownership. UI thread only. Never pass a CRT string to release. */
#ifndef SV_HOST_STRING_H
#define SV_HOST_STRING_H

#include <stdbool.h>
#include <stddef.h>

/** The host's shared empty juce::String text, or NULL when the host string helpers are not verified. */
const char* sv_host_empty_string(void);

/**
 * New host juce::String text holding a copy of the UTF-8 text (the shared empty text for ""), owned by the
 * caller as one reference, or NULL when the host string helpers are not verified. UI thread.
 */
const char* sv_host_string_from_utf8(const char* text);

/** Check the host header and at least bytes of text before taking ownership. */
bool sv_host_string_readable(const char* text, size_t bytes);

/**
 * Drop one reference to a host juce::String (such as one from sv_host_string_from_utf8). Does nothing when the
 * host is not verified. UI thread.
 */
void sv_host_string_release(const char* text);

#endif

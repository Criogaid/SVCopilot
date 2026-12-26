/* Shared host object layout, verified on 2.3.1.0. Borrowed on the UI thread.
 * Document::save and Render must agree on the project. Both Render track
 * loops pin the same array and count that voice enumeration traverses. */
#ifndef SV_LAYOUT_H
#define SV_LAYOUT_H

#define DOCUMENT_FIELD_PROJECT      0x2ae8
#define PROJECT_FIELD_TRACK_ARRAY   0x00c0
#define PROJECT_FIELD_TRACK_COUNT   0x00cc

#endif

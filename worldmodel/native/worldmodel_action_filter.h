#ifndef WORLDMODEL_ACTION_FILTER_H
#define WORLDMODEL_ACTION_FILTER_H
#include <stddef.h>
#include <stdint.h>
#if defined(_WIN32) && defined(WM_ACTION_FILTER_BUILD)
#define WM_API __declspec(dllexport)
#elif defined(_WIN32)
#define WM_API __declspec(dllimport)
#elif defined(__GNUC__) || defined(__clang__)
#define WM_API __attribute__((visibility("default")))
#else
#define WM_API
#endif
#ifdef __cplusplus
extern "C" {
#endif

#define WM_ABI_VERSION UINT32_C(1)
#define WM_ARTICULATED_ABI_VERSION UINT32_C(2)
#define WM_MAX_ACTIONS UINT32_C(16)
#define WM_MAX_OBSTACLES UINT32_C(32)
#define WM_MAX_SLICES UINT32_C(256)
#define WM_MAX_BODIES UINT32_C(64)

typedef enum wm_status_code {
 WM_STATUS_OK=0,WM_STATUS_NULL_POINTER=1,WM_STATUS_VERSION_MISMATCH=2,
 WM_STATUS_STRUCT_SIZE_MISMATCH=3,WM_STATUS_CAPACITY=4,
 WM_STATUS_INVALID_VALUE=5,WM_STATUS_DUPLICATE_ID=6,
 WM_STATUS_ALIAS_VIOLATION=7,WM_STATUS_INTERNAL_ERROR=8
} wm_status_code;
typedef enum wm_unit_code {WM_UNIT_METER=1,WM_UNIT_RADIAN=2,WM_UNIT_SECOND=3} wm_unit_code;
typedef enum wm_frame_code {WM_FRAME_WORLD=1,WM_FRAME_OBSTACLE_LOCAL=2} wm_frame_code;

typedef struct wm_filter_config {
 uint32_t struct_size,abi_version;
 double dt,confidence_sigma,robot_radius,safety_margin,angular_jerk_bound;
 uint32_t slices,position_unit,angle_unit,time_unit,world_frame,obstacle_local_frame,proposal_only;
} wm_filter_config;
typedef struct wm_action_segment {
 uint32_t struct_size,abi_version;uint64_t action_id;double start_world_m[3],end_world_m[3];
} wm_action_segment;
typedef struct wm_obstacle_belief {
 uint32_t struct_size,abi_version;uint64_t obstacle_id;
 double center_start_world_m[3],center_end_world_m[3];
 double orientation_obstacle_to_world[9],semi_axes_obstacle_m[3];
 double angular_velocity_world_rad_s[3],angular_acceleration_world_rad_s2[3];
 double angular_velocity_std_rad_s,angular_acceleration_std_rad_s2;
} wm_obstacle_belief;
typedef struct wm_action_filter_result {
 uint32_t struct_size,abi_version;uint64_t action_id,blocking_obstacle_id;
 uint32_t safe,reserved0;double minimum_quadratic_margin;uint32_t evaluated_pairs,reserved1;
} wm_action_filter_result;
typedef struct wm_filter_summary {
 uint32_t struct_size,abi_version,status,action_count,admissible_count,evaluated_pairs;
 uint32_t proposal_only,hardware_approved,execution_authorized,reserved0;
} wm_filter_summary;
typedef struct wm_articulated_action {
 uint32_t struct_size,abi_version;uint64_t action_id;
 uint32_t first_body_index,body_count;
} wm_articulated_action;
typedef struct wm_swept_body_segment {
 uint32_t struct_size,abi_version;uint64_t body_id;
 double start_world_m[3],end_world_m[3],radius_m;
} wm_swept_body_segment;
typedef struct wm_articulated_filter_result {
 uint32_t struct_size,abi_version;uint64_t action_id,blocking_body_id,blocking_obstacle_id;
 uint32_t safe,reserved0;double minimum_quadratic_margin;
 uint32_t body_count,evaluated_pairs;
} wm_articulated_filter_result;
typedef struct wm_articulated_filter_summary {
 uint32_t struct_size,abi_version,status,action_count,body_count,obstacle_count;
 uint32_t evaluated_pairs,admissible_count,proposal_only,hardware_approved,execution_authorized,reserved0;
} wm_articulated_filter_summary;

WM_API uint32_t wm_action_filter_abi_version(void);
WM_API uint32_t wm_filter_actions(
 const wm_filter_config*config,const wm_action_segment*actions,uint32_t action_count,
 const wm_obstacle_belief*obstacles,uint32_t obstacle_count,
 wm_action_filter_result*results,uint32_t result_capacity,wm_filter_summary*summary);
WM_API uint32_t wm_filter_articulated_actions(
 const wm_filter_config*config,
 const wm_articulated_action*actions,uint32_t action_count,
 const wm_swept_body_segment*bodies,uint32_t body_count,
 const wm_obstacle_belief*obstacles,uint32_t obstacle_count,
 wm_articulated_filter_result*results,uint32_t result_capacity,
 wm_articulated_filter_summary*summary);

#ifdef __cplusplus
}
#endif
#endif

#include <stdio.h>
#include "crtp_localization_service.c"

void initPositionEkf(float yaw, uint32_t nowMs);
void feedPositionEkf(positionMeasurement_t position);
float positionEkfState(unsigned axis);
float positionEkfHeadingComponent(void);

static TickType_t tick = 1000;
static unsigned enqueued;
static unsigned peerPositions;
static unsigned failures;
static bool legacyStop;
static measurement_t lastMeasurement;

TickType_t xTaskGetTickCount(void) { return tick; }

void estimatorEnqueue(const measurement_t* measurement)
{
  lastMeasurement = *measurement;
  enqueued++;
}

bool peerLocalizationTellPosition(int id, const positionMeasurement_t* position)
{
  (void)id;
  (void)position;
  peerPositions++;
  return true;
}

void crtpSupervisorSetEmergencyStop(void) { legacyStop = true; }
void crtpSupervisorNotifyEmergencyStopWatchdog(void) {}
int crtpSendPacket(CRTPPacket* packet) { (void)packet; return 0; }
int crtpSendPacketBlock(CRTPPacket* packet) { (void)packet; return 0; }
bool lpsSendLppShort(uint8_t id, void* data, size_t length)
{
  (void)id;
  (void)data;
  (void)length;
  return false;
}

int workerSchedule(void (*function)(void*), void* arg)
{
  (void)function;
  (void)arg;
  return -1;
}

bool lighthouseStoragePersistData(uint8_t base, bool geo, bool calibration)
{
  (void)base;
  (void)geo;
  (void)calibration;
  return false;
}

static void check(const char* name, bool pass)
{
  printf("%s %s\n", pass ? "PASS" : "FAIL", name);
  failures += !pass;
}

static void deliver(uint8_t channel, uint8_t size, const void* bytes, size_t bytesCount)
{
  CRTPPacket packet = { .size = size };
  packet.channel = channel;
  memcpy(packet.data, bytes, bytesCount);
  locSrvCrtpCB(&packet);
}

static void testDecoder(void)
{
  const struct CrtpExtPosition xyz = {1, -2.5f, 0.125f};
  deliver(EXT_POSITION, sizeof(xyz), &xyz, sizeof(xyz));
  const positionMeasurement_t p = lastMeasurement.data.position;
  check("decoder_legacy_xyz_preserves_si_and_signs", enqueued == 1 &&
        lastMeasurement.type == MeasurementTypePosition &&
        p.source == MeasurementSourceLocationService && p.captureTimeMs == tick &&
        p.x == 1 && p.y == -2.5f && p.z == 0.125f);

  deliver(EXT_POSITION, sizeof(xyz) - 1, &xyz, sizeof(xyz));
  deliver(EXT_POSITION, sizeof(xyz) + 1, &xyz, sizeof(xyz));
  check("decoder_legacy_rejects_wrong_size", enqueued == 1);

  const struct CrtpExtPosition invalid[] = {
    {NAN, 1, 0}, {1, INFINITY, 0}, {1, 0, -INFINITY}, {1000.5f, 0, 0},
  };
  for (size_t i = 0; i < sizeof(invalid)/sizeof(invalid[0]); i++) {
    deliver(EXT_POSITION, sizeof(xyz), &invalid[i], sizeof(invalid[i]));
  }
  check("decoder_legacy_rejects_nonfinite_and_out_of_bound_xyz", enqueued == 1);
  extPosStdDev = NAN;
  deliver(EXT_POSITION, sizeof(xyz), &xyz, sizeof(xyz));
  check("decoder_rejects_invalid_position_deviation", enqueued == 1);
  extPosStdDev = 0.01f;

  // Golden bytes shared with the Python transport test.
  const uint8_t aged[] = {1, 2, 0, 0, 0, 128, 63, 0, 0, 32, 192, 0, 0, 0, 62};
  deliver(EXT_POSITION_AGED, sizeof(aged), aged, sizeof(aged));
  check("decoder_v1_matches_python_bytes", enqueued == 2 &&
        lastMeasurement.data.position.captureTimeMs == tick - 2 &&
        lastMeasurement.data.position.y == -2.5f);
  deliver(EXT_POSITION_AGED, sizeof(aged) - 1, aged, sizeof(aged));
  deliver(EXT_POSITION_AGED, sizeof(aged) + 1, aged, sizeof(aged));
  check("decoder_v1_rejects_wrong_size", enqueued == 2);

  struct CrtpExtPositionAged sample = {2, 0, xyz};
  deliver(EXT_POSITION_AGED, sizeof(sample), &sample, sizeof(sample));
  check("decoder_v1_rejects_unknown_version", enqueued == 2);
  sample.version = 1;
  sample.ageMs = EXTERNAL_POSITION_MAX_AGE_MS;
  deliver(EXT_POSITION_AGED, sizeof(sample), &sample, sizeof(sample));
  check("decoder_v1_rejects_age_at_limit", enqueued == 2);
  sample.ageMs--;
  deliver(EXT_POSITION_AGED, sizeof(sample), &sample, sizeof(sample));
  check("decoder_v1_accepts_age_before_limit", enqueued == 3);

  my_id = 4;
  const extPositionPackedItem packed[] = {{4, 1250, -500, 3000}, {6, 50, 25, -10}};
  deliver(EXT_POSITION_PACKED, sizeof(packed), packed, sizeof(packed));
  check("decoder_packed_converts_mm_preserves_peers", enqueued == 4 && peerPositions == 1 &&
        lastMeasurement.data.position.x == 1.25f && lastMeasurement.data.position.y == -0.5f &&
        lastMeasurement.data.position.z == 3);
  deliver(EXT_POSITION_PACKED, sizeof(packed) - 1, packed, sizeof(packed));
  deliver(EXT_POSITION_PACKED, CRTP_MAX_DATA_SIZE + 1, packed, sizeof(packed));
  check("decoder_packed_rejects_partial_and_oversized_packets", enqueued == 4 && peerPositions == 1);

  uint8_t poseBytes[1 + sizeof(struct CrtpExtPose)] = {EXT_POSE};
  struct CrtpExtPose pose = {.x = 1, .qy = NAN};
  memcpy(&poseBytes[1], &pose, sizeof(pose));
  deliver(GENERIC_TYPE, sizeof(poseBytes) - 1, poseBytes, sizeof(poseBytes));
  deliver(GENERIC_TYPE, sizeof(poseBytes), poseBytes, sizeof(poseBytes));
  const uint8_t incompletePosePacked[] = {EXT_POSE_PACKED, 4};
  deliver(GENERIC_TYPE, sizeof(incompletePosePacked), incompletePosePacked, sizeof(incompletePosePacked));
  check("decoder_pose_rejects_incomplete_or_nonfinite_input", enqueued == 4);
  pose.qy = 0;
  pose.qw = 1;
  memcpy(&poseBytes[1], &pose, sizeof(pose));
  deliver(GENERIC_TYPE, sizeof(poseBytes), poseBytes, sizeof(poseBytes));
  check("decoder_valid_legacy_pose_retains_compatibility", enqueued == 5 &&
        lastMeasurement.type == MeasurementTypePose);
  const uint8_t stop = EMERGENCY_STOP;
  deliver(GENERIC_TYPE, 0, &stop, sizeof(stop));
  check("decoder_generic_empty_payload_is_ignored", !legacyStop);
  deliver(GENERIC_TYPE, 1, &stop, sizeof(stop));
  check("decoder_legacy_emergency_stop_is_preserved", legacyStop);
}

static void testEstimator(void)
{
  const struct CrtpExtPositionAged sample = {1, 200, {1, -2.5f, 0.125f}};
  deliver(EXT_POSITION_AGED, sizeof(sample), &sample, sizeof(sample));
  const positionMeasurement_t position = lastMeasurement.data.position;

  tick += 49;
  initPositionEkf(1.570796327f, tick);
  const float headingBefore = positionEkfHeadingComponent();
  feedPositionEkf(position);
  check("ekf_corrects_xyz_with_expected_signs", positionEkfState(0) > 0.99f &&
        positionEkfState(1) < -2.49f && positionEkfState(2) > 0.12f);
  check("ekf_xyz_does_not_replace_initial_heading", fabsf(headingBefore - 0.707107f) < 1e-5f &&
        positionEkfHeadingComponent() == headingBefore);

  tick++;
  initPositionEkf(0, tick);
  feedPositionEkf(position);
  check("ekf_drops_sample_that_expires_in_queue", positionEkfState(0) == 0 &&
        positionEkfState(1) == 0 && positionEkfState(2) == 0);

  tick = UINT32_MAX - 5U;
  deliver(EXT_POSITION_AGED, sizeof(sample), &sample, sizeof(sample));
  tick = 2;
  initPositionEkf(0, tick);
  feedPositionEkf(lastMeasurement.data.position);
  check("ekf_accepts_fresh_sample_across_clock_wrap", positionEkfState(0) > 0.99f);

  positionMeasurement_t lighthouse = position;
  lighthouse.source = MeasurementSourceLighthouse;
  initPositionEkf(0, tick);
  feedPositionEkf(lighthouse);
  check("ekf_keeps_existing_deck_position_path", positionEkfState(0) > 0.99f);
}

int main(void)
{
  testDecoder();
  testEstimator();
  return failures == 0 ? 0 : 1;
}

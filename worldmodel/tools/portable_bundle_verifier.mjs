import fs from 'node:fs';
import crypto from 'node:crypto';

class AbiError extends Error { constructor(code, message) { super(message); this.code = code; } }
const NUMBER = Symbol('canonical-number');
const pyString = value => JSON.stringify(value).replace(/[\u007f-\uffff]/g, character => `\\u${character.charCodeAt(0).toString(16).padStart(4, '0')}`);

function parseCanonical(text) {
  let index = 0;
  const whitespace = () => { while (/\s/.test(text[index] ?? '')) index++; };
  const value = () => {
    whitespace(); const ch = text[index];
    if (ch === '{') return object(); if (ch === '[') return array(); if (ch === '"') return string();
    if (text.startsWith('true', index)) { index += 4; return true; }
    if (text.startsWith('false', index)) { index += 5; return false; }
    if (text.startsWith('null', index)) { index += 4; return null; }
    const match = text.slice(index).match(/^-?(?:0|[1-9]\d*)(?:\.\d+)?(?:e[+-]?\d+)?/);
    if (!match) throw new AbiError('invalid_number', 'invalid JSON token');
    const raw = match[0]; index += raw.length;
    if (raw === '-0' || /e/.test(raw) || (/\.\d*0$/.test(raw) && !/\.0$/.test(raw))) throw new AbiError('invalid_number', 'noncanonical number');
    const numeric = Number(raw); if (!Number.isFinite(numeric)) throw new AbiError('invalid_number', 'nonfinite number');
    return { [NUMBER]: true, raw, value: numeric };
  };
  const string = () => {
    const start = index++;
    while (index < text.length) {
      if (text[index] === '\\') { index += 2; continue; }
      if (text[index++] === '"') {
        try { return JSON.parse(text.slice(start, index)); } catch { throw new AbiError('noncanonical_json', 'invalid string'); }
      }
    }
    throw new AbiError('noncanonical_json', 'unterminated string');
  };
  const array = () => { index++; const out = []; whitespace(); if (text[index] === ']') { index++; return out; } while (true) { out.push(value()); whitespace(); if (text[index] === ']') { index++; return out; } if (text[index++] !== ',') throw new AbiError('noncanonical_json', 'array separator'); } };
  const object = () => { index++; const out = {}; const keys = new Set(); whitespace(); if (text[index] === '}') { index++; return out; } while (true) { whitespace(); if (text[index] !== '"') throw new AbiError('noncanonical_json', 'object key'); const key = string(); if (keys.has(key)) throw new AbiError('duplicate_key', 'duplicate object key'); keys.add(key); whitespace(); if (text[index++] !== ':') throw new AbiError('noncanonical_json', 'object colon'); out[key] = value(); whitespace(); if (text[index] === '}') { index++; return out; } if (text[index++] !== ',') throw new AbiError('noncanonical_json', 'object separator'); } };
  const parsed = value(); whitespace(); if (index !== text.length) throw new AbiError('noncanonical_json', 'trailing input'); return parsed;
}
function canonical(value) {
  if (value && value[NUMBER] === true) return value.raw;
  if (value === null || typeof value === 'boolean') return String(value);
  if (typeof value === 'string') return pyString(value);
  if (Array.isArray(value)) return `[${value.map(canonical).join(',')}]`;
  return `{${Object.keys(value).sort().map(key => `${pyString(key)}:${canonical(value[key])}`).join(',')}}`;
}
const bytes = value => Buffer.from(`${canonical(value)}\n`, 'utf8');
const sha = value => crypto.createHash('sha256').update(bytes(value)).digest('hex');
function publicView(value) {
  if (value && value[NUMBER] === true) {
    if (!Number.isFinite(value.value)) throw new AbiError('invalid_number', 'nonfinite public number');
    return value.value;
  }
  if (Array.isArray(value)) return value.map(publicView);
  if (value && typeof value === 'object') return Object.fromEntries(Object.entries(value).map(([key, item]) => [key, publicView(item)]));
  return value;
}
function load(payload) {
  if (!payload.endsWith('\n')) throw new AbiError('noncanonical_json', 'missing LF');
  const bundle = parseCanonical(payload.slice(0, -1));
  if (!bytes(bundle).equals(Buffer.from(payload))) throw new AbiError('noncanonical_json', 'bytes differ');
  if (bundle.schema_version !== 'worldmodel-no-code-calibration-bundle/1.0') throw new AbiError('schema_mismatch', 'schema');
  for (const [name, section] of Object.entries(bundle.sections)) if (bundle.section_sha256[name] !== sha(section)) throw new AbiError('section_integrity', name);
  const without = { ...bundle }; delete without.bundle_id; if (bundle.bundle_id !== sha(without)) throw new AbiError('bundle_identity', 'identity');
  const manifest = bundle.manifest; if (manifest.frame !== 'world' || manifest.angle_unit !== 'rad' || manifest.angular_jerk_unit !== 'rad/s^3') throw new AbiError('unit_or_frame_mismatch', 'units');
  if (bundle.status.runtime_active !== false || bundle.status.hardware_approved !== false || bundle.status.execution_authorized !== false) throw new AbiError('authority_mismatch', 'authority');
  return bundle;
}
const required = { robot: ['body_id','joint_position','joint_velocity','pose.position_world','pose.orientation_world','linear_velocity_world','angular_velocity_world','contact_states'], obstacle: ['obstacle_id','center_world','velocity_world','center_covariance','velocity_covariance','orientation_world','semi_axes_mean','semi_axes_std','angular_velocity_world','angular_velocity_covariance','angular_acceleration_world','angular_acceleration_covariance'] };
function select(bundle, request) {
  const key = `${request.sensor_device}::${request.estimator_version}::${request.motion_regime}`; const safety = bundle.sections.safety_parameters[key];
  if (!safety || safety.status !== 'supported' || safety.embodiment !== request.embodiment) return { status: 'abstained_unsupported_runtime_group', error_code: 'unsupported_group' };
  const monitor = bundle.sections.coverage_monitor_initial_state, ledger = bundle.sections.delayed_label_ledger_initial_state;
  const config = { schema_version:'worldmodel-portable-rotational-safety-config/1.0', bundle_id:bundle.bundle_id, group_key:key, sensor_device:request.sensor_device, estimator_version:request.estimator_version, motion_regime:request.motion_regime, embodiment:request.embodiment, frame:'world', units:{angle:'rad',angular_jerk:'rad/s^3',position:'m',velocity:'m/s'}, reference_provenance:safety.reference_provenance, orientation_noise_bound_rad:safety.orientation_noise_bound_rad, angular_jerk_bound:safety.angular_jerk_bound, orientation_calibration_id:bundle.sections.orientation_calibration.calibration_id, jerk_calibration_id:bundle.sections.jerk_calibration.calibration_id, drift_monitor_policy:{alpha:monitor.alpha,alternative_exceedance_probability:monitor.alternative_exceedance_probability,alarm_delta:monitor.alarm_delta,calibration_id:monitor.calibration_id}, delayed_label_policy:{minimum_label_completion:ledger.minimum_label_completion,calibration_id:ledger.calibration_id}, required_state_fields:required, action_interface:{frame:'world',force_unit:'N',torque_unit:'N*m',fields:['action_id','force_world','torque_world','gripper_command'],proposal_only:true}, authority:{proposal_only:true,runtime_active:false,hardware_approved:false,execution_authorized:false} };
  config.configuration_id = sha(config); const internalConfigurationId = config.configuration_id;
  return { status:'portable_runtime_configuration_ready', configuration:publicView(config), internal_configuration_id:internalConfigurationId, canonical_evidence_source:'internal_numeric_lexeme_ast' };
}
function stateCheck(configuration, available) { const missing={}; for(const [group,fields] of Object.entries(required)){const absent=fields.filter(field=>!(available[group]??[]).includes(field));if(absent.length)missing[group]=absent;} return Object.keys(missing).length?{status:'abstained_incompatible_state_interface',error_code:'missing_state_field',missing_fields:missing}:{status:'state_interface_compatible',missing_fields:{}}; }

try {
  const request = JSON.parse(process.argv[3]); const bundle = load(fs.readFileSync(process.argv[2], 'utf8')); const selection = select(bundle, request);
  if (request.available_state_fields && selection.configuration) selection.state_check = stateCheck(selection.configuration, request.available_state_fields);
  console.log(JSON.stringify({status:'ok',bundle_sha256:crypto.createHash('sha256').update(fs.readFileSync(process.argv[2])).digest('hex'),...selection}));
} catch (error) { console.log(JSON.stringify({status:'error',error_code:error.code??'noncanonical_json'})); process.exitCode=2; }

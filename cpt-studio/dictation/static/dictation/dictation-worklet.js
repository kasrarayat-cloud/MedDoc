'use strict';
// QuillMD Dictation Studio: the recorder on the audio thread (SPEC 3.2 "Capture"; revision 5's V1-D-24).
//
// The microphone's samples arrive at the device's own rate (44.1 or 48 kHz; 16 or 24 from many a Bluetooth headset).
// Resampler turns them into one continuous stream of 16 kHz mono signed 16-bit samples: a windowed-sinc low-pass at 0.9 of
// the output's Nyquist, evaluated at each output sample's exact position, its taps normalised so silence stays silence.
// TakeRecorder then keeps only what push to talk keeps:
// - while the button is up, the last DICTATION_PREROLL_MS of audio in a memory ring, and nothing else;
// - a press starts a take with that ring as its pre-roll; a release ends the take DICTATION_POSTROLL_MS later; a press
//   inside that post-roll continues the same take and sends nothing;
// - after a take ends the ring starts empty, so the next pre-roll never reaches back past that take's last sample and no
//   sample is in two takes (a pre-roll cut that way is a seam);
// - Finish lets a running post-roll run out; a cut (Discard, the cap, a hidden tab, every end of the wipe list) ends a
//   take at once; the cap stops the stream at exactly its sample count.
// Offsets are the dictation's: the index of a sample in the dictation's whole recorded stream (all takes joined in order,
// from the first segment), never a segment's own. A take reports its first sample, its press (first + pre-roll), the
// pre-roll applied, its last release (for a take cut while held, the point it was cut), its end (one past its last
// sample) and the facts the page's capture counts read: its sample count, the post-roll applied, its samples at full
// scale and the page's own clock times it was given. Nothing here is kept after a take is handed over: the ring is zeroed
// at every press, take end and stop, and each batch of audio is transferred to the page, never copied.
(() => {
  const OUTPUT_RATE = 16000;
  const HALF_WIDTH = 16;  // taps on each side of an output sample, in input samples
  const FULL_SCALE = 32767;
  const BATCH_SAMPLES = 320;  // 20 ms of output sent to the page at once while nothing else happens
  const START_ZEROS = 2 * OUTPUT_RATE;  // two seconds: longer zeros are what the microphone gives

  function toSample(value) {
    const scaled = Math.round(value * FULL_SCALE);
    return scaled > FULL_SCALE ? FULL_SCALE : scaled < -32768 ? -32768 : scaled;
  }

  class Resampler {
    constructor(inputRate, outputRate = OUTPUT_RATE) {
      if (!Number.isInteger(inputRate) || inputRate < 8000 || inputRate > 384000) throw new RangeError('input rate');
      this.inputRate = inputRate;
      this.outputRate = outputRate;
      // the cut-off in cycles per input sample: 0.45 of the output rate, never above the input's own Nyquist
      this.cutoff = Math.min(0.45 * outputRate / inputRate, 0.45);
      this.history = new Float32Array(0);
      this.base = 0;  // the input index of history[0]
      this.received = 0;
      this.produced = 0;
      this.kernels = new Map();
    }

    // The taps of an output sample whose position is i0 + phase / outputRate, for inputs i0 - HALF_WIDTH + 1 to
    // i0 + HALF_WIDTH; phase is an integer, so a rational ratio reuses a handful of kernels.
    kernel(phase) {
      let taps = this.kernels.get(phase);
      if (taps) return taps;
      taps = new Float64Array(2 * HALF_WIDTH);
      const fraction = phase / this.outputRate;
      let sum = 0;
      for (let k = -(HALF_WIDTH - 1); k <= HALF_WIDTH; k++) {
        const distance = fraction - k;
        const x = 2 * this.cutoff * distance;
        const sinc = x === 0 ? 1 : Math.sin(Math.PI * x) / (Math.PI * x);
        const u = distance / HALF_WIDTH;
        const window = Math.abs(u) >= 1 ? 0 : 0.5 * (1 + Math.cos(Math.PI * u));
        const weight = sinc * window;
        taps[k + HALF_WIDTH - 1] = weight;
        sum += weight;
      }
      for (let i = 0; i < taps.length; i++) taps[i] /= sum;
      this.kernels.set(phase, taps);
      return taps;
    }

    // Every output the inputs so far allow, given HALF_WIDTH inputs of look-ahead; `final` pads the end with silence
    // until the output covers the input's whole duration: ceil(received x outputRate / inputRate) samples in all.
    drain(final) {
      const out = [];
      const total = Math.ceil(this.received * this.outputRate / this.inputRate);
      for (;;) {
        const position = this.produced * this.inputRate;
        const i0 = Math.floor(position / this.outputRate);
        if (final ? this.produced >= total : i0 + HALF_WIDTH >= this.received) break;
        const taps = this.kernel(position % this.outputRate);
        let acc = 0;
        for (let k = -(HALF_WIDTH - 1); k <= HALF_WIDTH; k++) {
          const index = i0 + k;
          if (index < this.base || index >= this.received) continue;
          acc += this.history[index - this.base] * taps[k + HALF_WIDTH - 1];
        }
        out.push(toSample(acc));
        this.produced += 1;
      }
      const next = Math.floor(this.produced * this.inputRate / this.outputRate) - HALF_WIDTH + 1;
      if (next > this.base) {
        const drop = Math.min(next - this.base, this.history.length);
        const kept = this.history.slice(drop);
        this.history.fill(0);
        this.history = kept;
        this.base += drop;
      }
      return Int16Array.from(out);
    }

    push(input) {
      const merged = new Float32Array(this.history.length + input.length);
      merged.set(this.history);
      merged.set(input, this.history.length);
      this.history.fill(0);
      this.history = merged;
      this.received += input.length;
      return this.drain(false);
    }

    flush() {
      return this.drain(true);
    }

    wipe() {
      this.history.fill(0);
      this.history = new Float32Array(0);
    }
  }

  function whole(value, name) {
    if (!Number.isInteger(value) || value < 0) throw new RangeError(name);
    return value;
  }

  class TakeRecorder {
    constructor({ prerollSamples, postrollSamples, capSamples, startOffset = 0 }) {
      this.preroll = whole(prerollSamples, 'prerollSamples');
      this.postroll = whole(postrollSamples, 'postrollSamples');
      this.cap = whole(capSamples, 'capSamples');
      this.offset = whole(startOffset, 'startOffset');  // the dictation offset of the next sample a take keeps
      this.ring = new Int16Array(this.preroll);
      this.ringAt = 0;
      this.ringFill = 0;
      this.ringSince = 'arm';  // what the ring has held audio since: 'arm' (the microphone armed) or 'take' (a take ended)
      this.ringFull = false;
      this.zeros = 0;  // zeros before the first sound
      this.state = this.offset >= this.cap ? 'stopped' : 'idle';  // 'idle' | 'pressed' | 'postroll' | 'stopped'
      this.take = null;
      this.finishing = false;
      this.batch = [];
      this.events = [];
    }

    keep(sample) {
      this.batch.push(sample);
      this.take.samples += 1;
      if (sample >= FULL_SCALE || sample <= -FULL_SCALE) this.take.fullScale += 1;
      this.offset += 1;
    }

    push(samples) {
      for (let i = 0; i < samples.length; i++) {
        const sample = samples[i];
        if (this.state === 'idle') {
          // a device that starts late may give zeros first: up to START_ZEROS of them are no sound yet
          if (sample === 0 && !this.ringFull && !this.ringFill && this.zeros < START_ZEROS) {
            this.zeros += 1;
            continue;
          }
          if (this.ring.length) {
            this.ring[this.ringAt] = sample;
            this.ringAt = (this.ringAt + 1) % this.ring.length;
            if (this.ringFill < this.ring.length) this.ringFill += 1;
          }
          // the first time the ring holds a whole pre-roll after arming: the page opens its button with it, so a
          // shortened pre-roll is always a seam
          if (!this.ringFull && this.ringFill >= this.ring.length) {
            this.ringFull = true;
            this.events.push({ type: 'ring-full' });
          }
        } else if (this.state === 'pressed' || this.state === 'postroll') {
          this.keep(sample);
          if (this.state === 'postroll') {
            this.take.postroll += 1;
            if (this.take.postroll >= this.postroll) this.endTake(false, null);
          }
          if (this.offset >= this.cap && this.state !== 'stopped') this.cut('cap', null);
        } else {
          return;
        }
      }
    }

    press(t) {
      if (this.state === 'postroll') {
        // a press inside the post-roll continues the take: its release is void and nothing is sent for either
        this.take.release = null;
        this.take.releaseT = null;
        this.take.postroll = 0;
        this.state = 'pressed';
        this.events.push({ type: 'continued' });
        return;
      }
      if (this.state !== 'idle') return;
      const fill = Math.min(this.ringFill, this.cap - this.offset);
      const first = this.offset;
      const start = this.ring.length ? (this.ringAt - fill + this.ring.length) % this.ring.length : 0;
      this.take = {
        first, press: first + fill, preroll: fill, seam: this.ringSince === 'take' && fill < this.ring.length,
        pressT: t, releaseT: null, release: null, postroll: 0, samples: 0, fullScale: 0,
      };
      this.state = 'pressed';
      for (let i = 0; i < fill; i++) this.keep(this.ring[(start + i) % this.ring.length]);
      this.ring.fill(0);
      this.ringFill = 0;
      this.events.push({ type: 'take-start', first, press: this.take.press, preroll: fill, seam: this.take.seam });
      if (this.offset >= this.cap) this.cut('cap', null);
    }

    release(t) {
      if (this.state !== 'pressed') return;
      this.take.release = this.offset;
      this.take.releaseT = t;
      this.take.postroll = 0;
      this.state = 'postroll';
      if (this.postroll === 0) this.endTake(false, null);
    }

    endTake(cut, t) {
      const take = this.take;
      const released = take.release !== null;
      this.events.push({
        type: 'take-end', first: take.first, press: take.press, preroll: take.preroll, seam: take.seam,
        release: released ? take.release : this.offset, end: this.offset, postroll: released ? take.postroll : 0,
        samples: take.samples, fullScale: take.fullScale, pressT: take.pressT,
        releaseT: released ? take.releaseT : null, cutT: released ? null : t, cut,
      });
      this.take = null;
      this.state = 'idle';
      this.ring.fill(0);
      this.ringFill = 0;
      this.ringSince = 'take';
      if (this.finishing) this.stop('finished');
    }

    // Finish: a take held now is released now, and a running post-roll runs out before the recorder stops.
    finish(t) {
      if (this.state === 'stopped') return;
      if (this.state === 'pressed') this.release(t);
      if (this.state === 'postroll') {
        this.finishing = true;
        return;
      }
      this.stop('finished');
    }

    // Discard, the cap, a hidden tab, leaving the screen and every end of the wipe list: a take ends at once.
    cut(reason, t) {
      if (this.state === 'stopped') return;
      if (this.state === 'pressed' || this.state === 'postroll') this.endTake(true, t);
      this.stop(reason);
    }

    stop(reason) {
      this.state = 'stopped';
      this.finishing = false;
      this.ring.fill(0);
      this.ringFill = 0;
      this.events.push({ type: 'stopped', reason, offset: this.offset });
    }

    // What the page is sent now: the kept audio and the events, in order, as one message; null while there is too little
    // to send (`minimum` samples and no event).
    drain(minimum = 0) {
      if (!this.events.length && (this.batch.length === 0 || this.batch.length < minimum)) return null;
      const audio = Int16Array.from(this.batch);
      this.batch.fill(0);
      this.batch = [];
      const events = this.events;
      this.events = [];
      return { audio, events };
    }
  }

  const exported = { OUTPUT_RATE, HALF_WIDTH, FULL_SCALE, BATCH_SAMPLES, Resampler, TakeRecorder, toSample };

  if (typeof registerProcessor === 'function' && typeof AudioWorkletProcessor === 'function') {
    class DictationRecorderProcessor extends AudioWorkletProcessor {
      constructor(options) {
        super();
        const settings = (options && options.processorOptions) || {};
        this.resampler = new Resampler(sampleRate);  // eslint-disable-line no-undef -- the worklet scope's own rate
        this.recorder = new TakeRecorder({
          prerollSamples: settings.prerollSamples, postrollSamples: settings.postrollSamples,
          capSamples: settings.capSamples, startOffset: settings.startOffset,
        });
        this.port.onmessage = event => this.command(event.data);
      }

      command(message) {
        if (!message || typeof message !== 'object') return;
        const t = typeof message.t === 'number' ? message.t : null;
        if (message.type === 'press') this.recorder.press(t);
        else if (message.type === 'release') this.recorder.release(t);
        else if (message.type === 'finish') this.recorder.finish(t);
        else if (message.type === 'cut') this.recorder.cut(typeof message.reason === 'string' ? message.reason : 'cut', t);
        this.send(0);
      }

      send(minimum) {
        const out = this.recorder.drain(minimum);
        // when it was heard, by the clock of the wall: a visit's page sees there what a sleeping device missed
        if (out) this.port.postMessage({ ...out, at: Date.now() }, [out.audio.buffer]);
        if (this.recorder.state === 'stopped') this.resampler.wipe();
      }

      process(inputs) {
        if (this.recorder.state === 'stopped') {
          this.send(0);
          return false;
        }
        const channel = inputs && inputs[0] && inputs[0][0];
        if (channel && channel.length) this.recorder.push(this.resampler.push(channel));
        this.send(BATCH_SAMPLES);
        return this.recorder.state !== 'stopped';
      }
    }
    registerProcessor('dictation-recorder', DictationRecorderProcessor);
  }

  if (typeof module === 'object' && module.exports) module.exports = exported;
})();

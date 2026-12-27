// Decode in the browser so both microphone and uploads use a single PCM contract.
export async function wav(blob: Blob) {
  if (!blob.size || blob.size > 12 * 1024 * 1024)
    throw Error("Choose an audio clip up to 12 MB.");
  const context = new OfflineAudioContext(1, 1, 16000);
  const decoded = await context
    .decodeAudioData(await blob.arrayBuffer())
    .catch(() => {
      throw Error("Couldn’t decode audio. Try a WAV file.");
    });
  if (decoded.duration > 30)
    throw Error("Choose a recording up to 30 seconds.");
  const n = decoded.length;
  const samples = new Float32Array(n);
  for (let c = 0; c < decoded.numberOfChannels; c++) {
    const channel = decoded.getChannelData(c);
    for (let i = 0; i < n; i++)
      samples[i] += channel[i] / decoded.numberOfChannels;
  }
  const data = new DataView(new ArrayBuffer(44 + n * 2));
  function tag(offset: number, s: string) {
    for (let i = 0; i < s.length; i++)
      data.setUint8(offset + i, s.charCodeAt(i));
  }
  tag(0, "RIFF");
  data.setUint32(4, 36 + n * 2, true);
  tag(8, "WAVEfmt ");
  data.setUint32(16, 16, true);
  data.setUint16(20, 1, true);
  data.setUint16(22, 1, true);
  data.setUint32(24, 16000, true);
  data.setUint32(28, 32000, true);
  data.setUint16(32, 2, true);
  data.setUint16(34, 16, true);
  tag(36, "data");
  data.setUint32(40, n * 2, true);
  for (let i = 0; i < n; i++)
    data.setInt16(
      44 + i * 2,
      Math.round(Math.max(-1, Math.min(1, samples[i])) * 32767),
      true,
    );
  return new Blob([data.buffer], { type: "audio/wav" });
}

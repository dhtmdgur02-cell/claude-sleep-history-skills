import {Config} from '@remotion/cli/config';

/**
 * 렌더 기본값 — chunk를 `-c copy`로 붙이려면 모든 chunk가 같은 설정이어야 한다.
 * 수면 롱폼은 어두운 화면이라 crf 18에서도 용량이 크지 않다.
 */
Config.setVideoImageFormat('jpeg');
Config.setCodec('h264');
Config.setCrf(18);
Config.setPixelFormat('yuv420p');
Config.setDelayRenderTimeoutInMilliseconds(60000);
// 리눅스 서버에 GPU가 없어 GL 오류가 나면: Config.setChromiumOpenGlRenderer('swangle');

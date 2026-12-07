import {continueRender, delayRender, staticFile} from 'remotion';
import {FONT_SANS, FONT_SERIF} from './theme';

/**
 * 폰트 로딩.
 *
 * `video/public/fonts/`에 Pretendard 세 굵기(+ 선택 Noto Serif KR)를 넣으면 그 폰트로,
 * 없으면 시스템 폰트로 그린다. 폰트가 없다고 렌더를 죽이지는 않는다(□□□만 막으려면
 * README의 2-3절대로 폰트를 넣어야 한다).
 */
type Face = {family: string; weight: string; file: string};

const FACES: Face[] = [
  {family: 'Pretendard', weight: '700', file: 'Pretendard-Bold.otf'},
  {family: 'Pretendard', weight: '600', file: 'Pretendard-SemiBold.otf'},
  {family: 'Pretendard', weight: '500', file: 'Pretendard-Medium.otf'},
  {family: 'Noto Serif KR', weight: '600', file: 'NotoSerifKR-SemiBold.otf'},
];

let started = false;

export const loadFonts = (): void => {
  if (started) return;
  started = true;
  if (typeof document === 'undefined') return;

  const handle = delayRender('Loading pretext fonts');
  let pending = FACES.length;
  let settled = false;
  const done = () => {
    if (settled) return;
    settled = true;
    continueRender(handle);
  };
  // 폰트 파일이 없거나 CDN이 느리면 4초 뒤 시스템 폰트로 진행한다.
  setTimeout(done, 4000);

  FACES.forEach(({family, weight, file}) => {
    const finish = () => {
      pending -= 1;
      if (pending <= 0) done();
    };
    try {
      const face = new FontFace(family, `url(${staticFile('fonts/' + file)})`, {weight});
      face
        .load()
        .then((loaded) => document.fonts.add(loaded))
        .catch(() => undefined)
        .then(finish, finish);
    } catch {
      finish();
    }
  });
};

export {FONT_SANS, FONT_SERIF};

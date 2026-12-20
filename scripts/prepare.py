"""Prepare a reference and numbered 10 fps contact sheets. Requires FFmpeg."""
import json, subprocess, sys, shutil
from pathlib import Path

def probe(path):
    info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',path]))
    streams=[s for s in info['streams'] if s['codec_type'] in ('video','audio') and not s.get('disposition',{}).get('attached_pic')]
    video=next(s for s in streams if s['codec_type']=='video')
    duration=max(float(s.get('duration') or 0) for s in streams+[info['format']])
    if duration<=0: raise ValueError('Unknown duration')
    return duration,video['index'],any(s['codec_type']=='audio' for s in streams)

def run(*args):
    subprocess.run(['ffmpeg','-nostdin','-v','error','-n',*args],check=True)

src=Path(sys.argv[1]).resolve(strict=True)
out=Path(sys.argv[2]).resolve()
duration,index,audio=probe(src)
out.mkdir(parents=True,exist_ok=False)
ref=out/('reference.mp4' if duration>15 else 'reference'+src.suffix)
if duration<=15:
    shutil.copyfile(src,ref)
else:
    for target in (15,14.96):
        speed=duration/target
        filters=[]
        while speed>2:
            filters.append('atempo=2')
            speed/=2
        filters.append('atempo='+str(speed))
        tmp=out/('test-'+str(target)+'.mp4')
        opts=['-map','0:a:0','-af',','.join(filters),'-c:a','aac'] if audio else []
        run('-i',src,'-map','0:'+str(index),'-vf',f'setpts=(PTS-STARTPTS)*{target/duration},fps=30:round=up,pad=ceil(iw/2)*2:ceil(ih/2)*2','-c:v','libx264','-preset','veryfast','-crf','18','-pix_fmt','yuv420p',*opts,'-t',str(target),'-movflags','+faststart',tmp)
        if probe(tmp)[0]<=15:
            tmp.rename(ref)
            break
        tmp.unlink()
    else: raise RuntimeError('Duration exceeds 15 seconds')
length,index,_=probe(ref)
run('-i',ref,'-map','0:'+str(index),'-vf','setpts=PTS-STARTPTS,fps=10:round=up,scale=240:320:force_original_aspect_ratio=decrease,pad=240:320:(ow-iw)/2:(oh-ih)/2,tile=5x4','-q:v','2',out/'sheet-%02d.jpg')
print(ref, duration, '->', length, 'seconds')

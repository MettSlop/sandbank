import sys
from PIL import Image, ImageDraw
n=sys.argv[2:]; S=(480,512); c=min(3,len(n)); im=Image.new('RGB',(c*490,((len(n)-1)//c+1)*520),'#111')
for i,a in enumerate(n): im.paste(Image.open(f'/tmp/sandbank-test/pics/moon/{a}.png').convert('RGB'),((i%c)*490,(i//c)*520))
im.save(sys.argv[1])

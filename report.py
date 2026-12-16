"""Build the Chinese project report from two original runs and five supplementary runs (ReportLab, Windows)."""
from pathlib import Path
import csv, math, statistics, os
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont

root=Path(__file__).resolve().parent
for key,file in [('cn','msyh.ttc'),('bd','msyhbd.ttc')]:
    fm.registerFont(TTFont(key, os.environ.get('FONT_'+key.upper(),'C:/Windows/Fonts/'+file),subfontIndex=0))
W,H=A4
C=canvas.Canvas(str(root/'SpMV项目报告.pdf'),pagesize=A4,invariant=1)
C.setTitle('多核 CPU 上的稀疏矩阵向量乘法优化')
C.setAuthor('SpMV · 计算机组成与体系结构课程项目')
ink='#122E40'; teal='#00796E'; slate='#465E70'; muted='#51697A'; rule='#CDDADB'
orange='#A54420'; pale='#EBF4F2'; blue='#285D9A'
X=44
R=W-X
def txt(x,y,s,size=10,color=ink,font='cn',align='left'):
    s=str(s)
    C.setFillColor(HexColor(color)); C.setFont(font,size)
    {'left':C.drawString,'right':C.drawRightString,'center':C.drawCentredString}[align](x,H-y,s)
def line(x,y,x2,y2,c=rule,w=.7):
    C.setStrokeColor(HexColor(c)); C.setLineWidth(w); C.line(x,H-y,x2,H-y2)
def box(x,y,w,h,c):
    C.setFillColor(HexColor(c)); C.rect(x,H-y-h,w,h,stroke=0,fill=1)
def para(y,s,x=X,width=507,size=10.6,lead=18,color=slate):
    import re
    words=re.findall(r"[a-zA-Z0-9_./+%×^=<>−-]+|.",s)
    rows=[]; buf=''
    for w in words:
        if fm.stringWidth(buf+w,'cn',size)>width and buf and w not in '，。；：！？、）”。':
            rows.append(buf.rstrip()); buf=w.lstrip()
        else: buf+=w
    if buf: rows.append(buf)
    for row in rows:
        txt(x,y,row,size,color);y+=lead
    return y
def heading(y,s):
    txt(X,y,s,14,ink,'bd')
def page(num,topic,title,sub):
    anchor=f'page-{num}'
    C.bookmarkPage(anchor)
    C.addOutlineEntry(f'{num:02}  {topic}',anchor,0,False)
    txt(X,39,'计算机组成与体系结构    /    课程项目',9,teal,'bd')
    txt(R,39,'SpMV    /    '+topic,9,muted,'cn','right')
    line(X,52,R,52,teal,1.3)
    txt(X,93,title,22,ink,'bd')
    para(121,sub,size=10.7,lead=17)
    line(X,793,R,793)
    txt(X,812,'单机实验     /     Intel Core i5-12400     /     2026.12.16',8.5,muted)
    txt(R,812,f'{num:02}    /    09',9,teal,'bd','right')
def table(y,headers,rows,widths,h=26,sz=9.5,accent=-1):
    x=X; w=sum(widths)
    box(x,y,w,h,ink)
    for n,row in enumerate([headers]+rows):
        if n>0 and n%2==0: box(x,y,w,h,'#F0F5F5')
        j=x
        for col,(value,width) in enumerate(zip(row,widths)):
            f='bd' if n==0 or col==accent else 'cn'
            colr='#FFFFFF' if not n else teal if col==accent else ink
            if fm.stringWidth(str(value),f,sz)>width-7: print('wide cell',value,width)
            txt(j+6 if not col else j+width-6,y+h*.65,str(value),sz,colr,f,'left' if not col else 'right')
            j+=width
        y+=h
    line(x,y,x+w,y)
    return y
def bar(y,lab,val,mx,value,c=teal):
    txt(X,y,lab,10,slate)
    box(186,y-9,289*val/mx,10,c)
    txt(R,y,value,10,c,'bd','right')
def note(y,s):
    line(X,y,R,y,rule)
    return para(y+19,s,size=9.2,lead=15,color=muted)
def rows(folder,name):
    with (root/'results'/folder/name).open(encoding='utf8') as f: return list(csv.DictReader(f))
def load(folder):
    return {(r['matrix'],int(r['threads']),r['method']):{k:float(v) for k,v in r.items() if k not in ('matrix','method')} for r in rows(folder,'summary.csv')}
A,B=load('main'),load('repeat')
peaks={int(r['threads']):(float(r['triad_GBs']),float(r['fma_GFLOPs'])) for r in rows('main','peaks.csv')}
st='stencil27'; em='email-EuAll'; ec='mac_econ_fwd500'
M=['uniform_4','shuffled_4','clustered_4','uniform_12','shuffled_12','clustered_12','uniform_24','shuffled_24','clustered_24',em,ec,st]
def mtx(m):
    if m in (em,ec,st): return {em:'邮件图',ec:'宏观经济',st:'27 点模板'}[m]
    pattern,k=m.split('_')
    return {'uniform':'均匀','shuffled':'打散','clustered':'集中'}[pattern]+'  k='+k
def metric(m,v='adaptive',key='median_ms',nt=6,d=A):
    return d[m,nt,v][key]
def speed(m,d=A,t=6):
    return metric(m,key='vs_rows',nt=t,d=d)
def payback(d):
    cost=(metric(st,key='plan_us',d=d)-metric(st,'rows','plan_us',d=d))/1000
    return max(1,math.floor(cost/(metric(st,'rows',d=d)-metric(st,d=d)))+1)
def f(v,n=3):return f'{v:.{n}f}'
def sp(v):return f'{v:.2f}×'
def fps(v):return f'{v:.2f}'

page(1,'结果摘要','多核 CPU 上的稀疏矩阵向量乘法优化',
     '通过 CSR 行分区与跨行 AVX2 向量化，研究不同稀疏结构下的计算成本。')
heading(170,'相同的运算，三种不同的结果')
para(196,'稀疏矩阵向量乘法 y = Ax 常出现在迭代求解中。固定矩阵后，多个向量可以复用同一份计算计划。本实验比较等行分配、按非零元分配和向量化，观察每次乘法节省的时间能否抵消预处理。')
table(261,['6 线程主测','等行基线 / ms','自适应 / ms','主测比值','复测比值'],
    [[mtx(m),f(metric(m,'rows')),f(metric(m)),f(speed(m))+'×',f(speed(m,B))+'×'] for m in (st,em,ec)],
    [116,109,100,94,88],31,10,3)
para(410,'比值为同线程等行标量 CSR 耗时除以自适应耗时，超过 1 表示加速。每次实验取 20 个计时样本的中位数。主测与复测均完整保留，结果未按快慢筛选。',size=9.4,lead=16)
heading(475,'决定性能的是能复用什么')
para(506,f'结构化网格中，相邻行的系数相同且列号依次平移。逐项验证后，四个 AVX2 通道并行计算四行。主测相对同线程 HPCG 参考内核为 {sp(metric(st,"hpcg")/metric(st))}，相对自写等行基线为 {sp(speed(st))}。预处理约 {metric(st,key="plan_us")/1000:.2f} ms，按主测中位数估算，第 {payback(A)} 次乘法开始获益。')
para(592,f'邮件图中，等行分配时最重分区包含的非零元数约为平均值的 {metric(em,key="rho"):.2f} 倍。重新分配边界后，六线程主测得到 {sp(speed(em))}。宏观经济矩阵的负载本就均匀，主测自适应耗时更长，两条路径实际执行相同的标量内核。')
para(671,'工程采用 C++17 和 OpenMP 从零实现。用两组公开矩阵、九组合成矩阵和一组网格，分别观察数据分布、稀疏度和线程数的影响。实验限于单机、双精度和固定输入。')
note(740,'数据来自 results/main 与 results/repeat。此处比较热态 SpMV 内核，矩阵读入与计划构造另计。第 5 页给出包含计划构造的估算，第 7 页讨论复测和波动。第 9 页另列五轮补测。')
C.showPage()

page(2,'实现方法','按工作量划分连续行','每个线程写回一段完整的输出行。线程之间共享只读的矩阵和向量，不需要原子加法。')
heading(165,'用三个数组表示矩阵')
para(193,'CSR 按行压缩非零元。第 i 行从 ptr[i] 开始，在 ptr[i+1] 之前结束。col 给出列号，val 保存双精度系数。计算时依次取出 val[j] 与 x[col[j]] 的乘积并累加，所以读取 x 的次序受列索引控制。')
table(255,['示例数组','内容（下标从 0 开始）','含义'],[
    ['ptr','[0, 2, 2, 5]','第二行为空'],
    ['col','[0, 2, 0, 1, 2]','列号决定读取位置'],
    ['val','[3, 1, 2, −1, 4]','5 个非零元'],
    ['x → y','[1, 2, 3] → [6, 0, 12]','每行独立求和']], [111,217,179],26,10)
heading(423,'行数相同，乘加次数可能差很多')
para(451,'以 8 行、2 个线程为例，行长依次为 8、2、1、1、1、1、1、1。等行分配把两条较长的行分给同一线程。按累计非零元切分时，以 8 为目标，在第一行结束时就达到了这个数。')
for j,(name,l,r) in enumerate([('平均分行',12,4),('按非零元分区',8,8)]):
    y=518+j*36
    txt(X,y+12,name,10,ink,'bd')
    box(161,y,l*24,18,teal);box(161+l*24,y,r*24,18,blue)
    txt(161+l*12,y+13,f'{l}',9,'#FFFFFF','bd','center')
    txt(161+l*24+r*12,y+13,f'{r}',9,'#FFFFFF','bd','center')
para(600,'两种颜色代表两个线程，数字代表分到的非零元数。示例中两个线程各承担 8 次乘加。若目标落在某一行的中间，保留完整行仍可能使分区无法完全均衡。',size=9.4,lead=16)
heading(660,'何时改变分区')
para(687,'令 ρ 为最重分区非零元数与均值之比。在 T 个等行区间读取行指针，当 ρ > 1.15 时，对 j × nnz / T 向上取整并二分查找新边界。普通计划开销约为 O(T log m)，m 为行数。阈值是本次实现的经验设定。')
note(751,'对应核心仓库 src/kernels.hpp 中的 row_cut、plan 和 run。单条极长行仍然不能拆开，这限制了负载均衡的收益。')
C.showPage()

page(3,'向量化','四个通道可以计算四个输出行','对相邻行做精确验证后，每次载入四个连续的向量元素，同时更新四个输出值。')
heading(163,'行内 AVX2 如何工作')
para(191,'常规路径把四个列号装入索引寄存器，使用 gather 取得四个可能分散的向量元素，再用 FMA 与系数相乘并累加。最后需要把四个通道的部分和相加，余下不足四个元素的部分使用标量。自适应策略只在平均行长至少为 16 时默认选这个路径。')
heading(277,'另一种排列方式')
para(304,'相邻两行长度相同，系数逐项相等，后一行的对应列号恰好比前一行大 1，就能共享一组系数。下表示范长度为 3 的一段平移结构。')
table(350,['输出行','系数 a 读取','系数 b 读取','系数 c 读取'],[
    [f'y[{i}]',f'x[{i}]',f'x[{i+2}]',f'x[{i+4}]'] for i in range(4)],[104,133,135,135],26,10,2)
para(505,'例如计算 b 这一列时，一条向量加载指令取出 x[2] 到 x[5]，再把 b 广播给四个通道。每个通道对应一个最终输出，因此不需要横向求和。长段用四个独立累加寄存器一次计算 16 行。')
heading(587,'先采样，再逐行验证')
para(613,'将相邻行对划入 67 段，抽查各段中点。至少 34 对匹配才触发完整检查。只有同一线程分区内连续至少四行通过逐项比较，才复用首行系数与列偏移。未匹配的边界行、短段和尾行仍逐行求和。采样判断失误只影响路径选择。')
para(694,'完整检查最坏需要扫描所有非零元。矩阵值、列号、行边界或线程数改变后必须重建计划。仅向量 x 改变时可继续复用。')
note(751,'对应核心仓库 src/kernels.hpp 的 translates、find_runs、panel 和 apply_runs。测试包含数值近似相同但并不等价的行，以及列号错位的反例。')
C.showPage()


page(4,'实验设计','固定线程数，单独测量预处理成本','在相同的输入、精度和编译参数下比较每种内核。HPCG 参考实现仅用于结构化网格。')
heading(163,'输入矩阵与对照')
table(181,['输入','维度（方阵）','非零元数','用途'],[
  ['9 个合成矩阵','240,000','96 万至 576 万','控制行长与分布'],
  ['64³ 网格','262,144','6,859,000','验证跨行复用'],
  ['email-EuAll','265,214','420,045','空行、长尾与负载偏斜'],
  ['mac_econ_fwd500','206,500','1,273,389','较均匀的真实输入']], [135,98,113,161],27,9.5)
para(344,'合成矩阵平均行长 k 取 4、12、24。均匀组每行 k 个元素。集中组前四分之一的行长为 13k/4，其余行长 k/4。打散组打乱相同行长序列。列号在 2048 列窗口内生成。数值、列号和行序固定随机种子。')
para(424,'网格中心系数取 26，有效邻点为 −1，边界之外的点不参与求和。上游参考实现保留 OpenMP，关闭 MPI，直接共享同一份值与列号数组。上游行长按单字节存储，邮件图最长行有 930 项，因此只用自写的 32 位 CSR 处理真实输入。')
heading(509,'复现条件')
para(537,'Windows 10，i5-12400（6 核 12 线程），约 16 GB 内存。GCC 16.2.0 使用 -O3、-std=c++17、-march=native、-fopenmp 和 -static。线程档位为 1、2、4、6、12。由系统调度，不强制绑核。')
para(605,'每个输入均跑等行标量、按非零元分区、等行 AVX2、均衡 AVX2、自适应五种方法。网格另跑 HPCG。每配置预热 3 次，先与 long double 逐行比对。20 轮正式测量轮换并反转顺序，每轮连续运行 3 次，记录平均单次时间。')
para(688,'每次完整实验含 305 个配置、6,100 条计时。稳态耗时包含组队和写回。计划创建额外测量，普通路径取 200 次平均，整表检查路径取 5 次平均。')
note(751,'真实输入按 SuiteSparse 原版哈希验证。HPCG 固定在 114602d，三维网格由本项目生成。原始 CSV 中的每一行代表一轮计时。')
C.showPage()

page(5,'核心结果','重复多少次才能抵消预处理成本','在六线程 27 点模板上，跨行复用的收益来自减少重复读取，以及一次生成多个输出。')
heading(166,'图 1    六线程网格主测耗时（毫秒，越短越好）')
for i,(lab,v) in enumerate([('等行标量 CSR','rows'),('按非零元分区','nnz'),('行内 AVX2','avx2'),('均衡分区和 AVX2','nnz_avx2'),('HPCG 参考内核','hpcg'),('自适应跨行复用','adaptive')]):
    z=metric(st,v);bar(202+27*i,lab,z,10,f(z),teal if v=='adaptive' else blue if v=='hpcg' else '#778FA0')
para(372,'仅按非零元分区或在单行内向量化，耗时仍接近基线。跨行复用后，系数从首行广播到多个输出，向量读取由分散访问改为连续加载。此处比较完整组合，未将两项收益进一步拆分。')
heading(448,'计入构造计划后的主测估算')
def total(d,v,r):return metric(st,v,'plan_us',d=d)/1000 + r*metric(st,v,d=d)
table(466,['乘法次数','等行总计 / ms','自适应总计 / ms','含建表加速比'],[
    [str(i),f(total(A,'rows',i),2),f(total(A,'adaptive',i),2),sp(total(A,'rows',i)/total(A,'adaptive',i))] for i in (1,3,4,10,100)],
    [94,128,149,136],25,10,3)
para(646,f'总时间近似为建表耗时加上调用次数乘以单次耗时。主测构造计划需 {metric(st,key="plan_us")/1000:.2f} ms，单次节省 {metric(st,"rows")-metric(st):.2f} ms，预计第 {payback(A)} 次开始获益。复测建表需 {metric(st,key="plan_us",d=B)/1000:.2f} ms，预计第 {payback(B)} 次开始获益。只用一次时，等行标量更快。')
note(736,'总时间由独立测量估算，未计文件读入和通用 CSR 构造。HPCG 视图适配成本没有计时，故上表使用自写等行基线。固定矩阵重复运行，不代表完整求解器加速。')
C.showPage()

page(6,'带宽与建模','用 Roofline 解释访存约束','模型使用六线程实测的双精度 FMA 吞吐与 triad 有效带宽。横纵轴均为对数刻度。')
bw,peak=peaks[6]
heading(166,'图 2    长行集中组三种稀疏度下的自适应性能与 Roofline')
def lx(v): return 103+(math.log10(v)+2)/4*409
def ly(v): return 399-(math.log10(v)+1)/4*186
for n in [.1,1,10,100,1000]:
    line(103,ly(n),512,ly(n))
    txt(94,ly(n)+3,str(n),8,slate,'cn','right')
for n in [.01,.1,1,10,100]:
    line(lx(n),213,lx(n),399,rule,.5)
    txt(lx(n),416,str(n),8,slate,'cn','center')
txt(103,198,'性能（GFLOP/s）',9,muted)
txt(512,438,'算术强度（FLOP/B）',9,muted,'cn','right')
line(lx(.01),ly(.01*bw),lx(peak/bw),ly(peak),teal,2)
line(lx(peak/bw),ly(peak),lx(100),ly(peak),teal,2)
txt(lx(peak/bw),ly(peak)-9,f'转折点 {peak/bw:.2f}',8.5,teal,'bd','center')
for m,c in [('clustered_4',orange),('clustered_12',blue),('clustered_24',teal)]:
    z=A[m,6,'adaptive'];cx=lx(z['AI']);cy=ly(z['GFLOPs'])
    C.setFillColor(HexColor(c));C.circle(cx,H-cy,3.7,stroke=0,fill=1)
    x2,y2={'clustered_4':(179,282),'clustered_12':(267,282),'clustered_24':(273,378)}[m]
    line(cx,cy,x2,y2-4,c,.8)
    txt(x2-4 if m=='clustered_4' else x2+4,y2,mtx(m),8.3,c,'bd','right' if m=='clustered_4' else 'left')
para(469,f'经验上限取 min({peak:.2f}, {bw:.2f} × I)，其中 I 是每字节浮点操作数。每个非零元计 2 次运算。按完整遍历一次矩阵、向量和输出估算，逻辑字节 B = 12 × nnz + 4 × (行数 + 1) + 8 × (列数 + 行数)，I = 2 × nnz / B。',size=10.2,lead=17)
table(526,['输入','I','等行 GB/s','自适应 GB/s','自适应 GFLOP/s','模型 GFLOP/s'],[
    [mtx(m),f(metric(m,key='AI')),fps(metric(m,'rows','effective_GBs')),fps(metric(m,key='effective_GBs')),fps(metric(m,key='GFLOPs')),fps(min(peak,bw*metric(m,key='AI')))] for m in ('clustered_4','clustered_12','clustered_24',em,st)],
    [82,55,79,88,105,98],21,8.9,3)
para(678,'三档平均行长 k 的算术强度均在转折点左侧。k 从 4 增至 24，矩阵工作集随之增大，主测有效带宽下降。缓存命中和跨行复用可减少实际读取量。按逻辑字节推算的带宽可能高于 triad，不能据此判断真实内存带宽超过硬件上限。',size=9.8,lead=16)
note(741,'校准使用 192 MiB 工作集，triad 每元素计 24 字节。12 路独立的向量 FMA 估计计算吞吐。每档预热 1 次，正式 7 次取中位数。这些都是经验参照值，未读取硬件性能计数器。')
C.showPage()


page(7,'复测与局限','输入分布改变了并行优化的收益','下表覆盖全部 12 个输入。各行均比较 6 线程，使用各自轮次的等行标量 CSR 作为基线。')
table(155,['矩阵','ρ','基线 ms','自适应 ms','主测比值','复测比值'],[
    [mtx(m),f(metric(m,key='rho'),2),f(metric(m,'rows')),f(metric(m)),f(speed(m))+'×',f(speed(m,B))+'×'] for m in M],
    [114,54,80,94,83,82],21.5,9.2,4)
para(463,'合成矩阵 k 为每行平均非零元数。k 分别为 4、12、24 时，非零元占比分别为 0.00167%、0.005% 和 0.01%。集中组在两轮中均有收益。打散组的长行数量相同，但分区之间更均衡，收益更小。',size=9.6,lead=16)
heading(538,'如何理解波动')
def iq(m,v):
    return '–'.join(f(metric(m,v,k),2) for k in ['q1_ms','q3_ms'])
para(566,f'邮件图主测等行基线的四分位区间为 {iq(em,"rows")} ms，自适应为 {iq(em,"adaptive")} ms。两轮都看到收益，具体大小随运行状态变化。宏观经济矩阵与打散 k=4 的自适应方案执行和基线相同的标量路径，不能把计时差直接归因于算法。')
para(647,f'模板的主测内核时间为 {f(metric(st))} ms，复测为 {f(metric(st,d=B))} ms。与各自同轮 HPCG 参考内核比较得到 {sp(metric(st,"hpcg")/metric(st))} 和 {sp(metric(st,"hpcg",d=B)/metric(st,d=B))}。没有统一控制后台负载、CPU 频率及线程亲和性，即使使用中位数也不能消除所有干扰。')
note(735,'数值以原始 CSV 计算后再四舍五入。只比较同一轮、同一矩阵、同一线程的中位数。两轮运行足以检查收益方向，不能证明所有机器、输入和工作负载上都有相同加速。')
C.showPage()

page(8,'验证与复现','复查数值正确性和实验记录','课程项目以算子级实验为范围。单线程扩展比、同线程优化比以及完整应用的总耗时有不同的含义。')
heading(163,'线程扩展与边界')
table(182,['模板主测','等行 ms','自适应 ms','HPCG ms','自适应相对自身 1 线程'],[
    [f'{t} 线程',f(metric(st,'rows',nt=t)),f(metric(st,nt=t)),f(metric(st,'hpcg',nt=t)),sp(metric(st,key='same_method_scaling',nt=t))] for t in (1,2,4,6,12)],
    [82,81,85,86,173],23,9.5,4)
para(348,'六线程在本轮模板读数中最快。增加到十二线程后，物理核心上的两个硬件线程会共享资源，内存带宽和调度开销都可能限制扩展。当前没有单独测量各因素贡献。',size=10,lead=17)
heading(411,'正确性与复跑步骤')
err=max(r['max_abs_error'] for d in (A,B) for r in d.values())
para(436,f'35 个小矩阵分别以 3 档线程和 5 种内核验证，共 525 组。另测文件解析、错误输入、模板邻接与真实矩阵。两轮正式实验每个配置都通过误差检查，逐元素绝对误差最大值为 {err:.3g}，阈值为 1e-10 × (1 + |参考值|)。',size=10,lead=17)
para(509,'前八页的计时使用 c3a1ea3，见 results/main 和 results/repeat。新机器需支持 AVX2 与 FMA。克隆核心仓库的 course/hpcg 分支后，进入 course-spmv。先用 python run.py --quick 快测，再用 python run.py --hpcg 离线复跑。',size=10,lead=17)
heading(592,'来源与许可')
links=[
 ('HPCG Benchmark，固定提交 114602d，参考内核及 BSD-3-Clause 许可','https://github.com/hpcg-benchmark/hpcg/tree/114602d458d1034faa52b71e4c15aba9b3a17698'),
 ('SuiteSparse Matrix Collection，数据许可 CC BY 4.0，引用及版本见 SOURCES.md','https://sparse.tamu.edu/about'),
 ('J. Leskovec 等，SNAP/email-EuAll，矩阵 ID 2289，2005','https://sparse.tamu.edu/SNAP/email-EuAll'),
 ('S. Williams 等整理，Williams/mac_econ_fwd500，矩阵 ID 2376，2008','https://sparse.tamu.edu/Williams/mac_econ_fwd500'),
 ('S. Williams 等，Roofline 性能模型，Communications of the ACM，2009','https://doi.org/10.1145/1498765.1498785'),
 ('HPCG 上游 PR #87，参考算子回归测试，含两个网格的复测说明','https://github.com/hpcg-benchmark/hpcg/pull/87')]
for i,(s,url) in enumerate(links):
    y=618+20*i;txt(X,y,f'[{i+1}]  '+s,9.1,blue)
    C.linkURL(url,(X,H-y-3,R,H-y+11),relative=0,thickness=0)
line(X,737,R,737,rule)
txt(X,755,'2026 年 12 月 16 日提交 PR #87，截至 18 时仍待审查及合并。公开测试核对 66 行，性能数据来自独立工程。',9.2,muted)
txt(X,772,'课程要求见第 8 讲第 67–70 页。Codex 辅助编写代码、运行实验和整理材料，详见资料仓库 LOG.md。',9.2,muted)
C.showPage()
# Additional cohort. All ratios use the numerator and denominator of the same run.
supplement=rows('replication','summary.csv')
replicas={r['matrix']:r for r in supplement if int(r['threads'])==6}
coverage={r['matrix']:r for r in rows('replication','plan.csv') if int(r['threads'])==6}
if len(supplement)!=60 or set(coverage)!=set(M) or set(replicas)!=set(M):
    raise ValueError('Run tools/verify_submission.py to check the archived results')
page(9,'附录 / 离线复现','五轮补测中，哪些收益能重复观察到？',
     '同一台机器依次重新编译、核验和测量。下表使用同轮、同输入、同线程的等行耗时除以自适应耗时。')
heading(161,'六线程内核加速比（倍）')
ids=(st,em,ec,'clustered_24')
records=[]
for m in ids:
    r=replicas[m]
    measurements=[float(r[f'run_{j:02d}']) for j in range(1,6)]
    records.append([mtx(m)]+[f(v) for v in measurements]+[f(statistics.median(measurements)),f"{r['faster_runs']} / 5"])
table(178,['输入','01','02','03','04','05','中位数','更快轮数'],records,
      [106,53,53,53,53,53,68,68],22.4,9.2,6)
para(313,'网格和邮件图在五轮中均加速。经济矩阵沿用相同的标量路径，五次比值分布在 1 的两侧。每轮含 6,100 条计时。五轮合计 30,500 条，和前八页的两轮分开统计。结果用于描述同机波动，不能直接推断其他平台的表现。',size=9.8,lead=16)
heading(382,'图 3    邮件图重新分区前后的工作量')
txt(X,405,'各分区的非零元数（千项）',9.3,slate)
for x,c,s in [(366,blue,'等行分区'),(455,teal,'自适应分区')]:
    box(x,397,12,8,c)
    txt(x+17,405,s,9.1,slate)
old,new=[[int(s) for s in coverage[em][k].split('|')] for k in ('equal_row_nnz','adaptive_nnz')]
if len(old)!=6 or len(new)!=6 or sum(old)!=sum(new):
    raise ValueError('Incorrect six-way assignment')
bottom=525
for j,(a,b) in enumerate(zip(old,new)):
    x=X+507*(j+.5)/6
    for xoff,v,c in ((-15,a,blue),(15,b,teal)):
        height=95*v/max(old+new)
        box(x+xoff-10,bottom-height,20,height,c)
        txt(x+xoff,bottom-height-5,f'{v/1000:.1f}',8.4,c,'bd','center')
    txt(x,bottom+15,'分区 '+str(j+1),8.5,muted,'cn','center')
line(X,bottom,R,bottom,rule,.7)
para(564,f'最重分区从 {max(old):,} 项降到 {max(new):,} 项，最大值与均值之比从 {max(old)*6/sum(old):.3f} 降到 {max(new)*6/sum(new):.3f}。两种方案处理的非零元总数都是 {sum(old):,}。分区负载接近后，间接寻址和线程调度仍会影响时间。',size=9.8,lead=16)
s=coverage[st]
big,small,scalar,n=[int(s[name]) for name in ('panel16_rows','panel4_rows','scalar_only_rows','rows')]
if big+small+scalar!=n:
    raise ValueError('Incorrect stencil coverage')
heading(622,f'六线程网格中，{(big+small)/n:.2%} 的行进入跨行向量化循环')
offset=X
for count,color in [(big,teal),(small,blue),(scalar,'#91A5B1')]:
    width=507*count/n
    box(offset,640,width,14,color)
    offset+=width
for x,desc,color in [(X,f'每批 16 行    {big:,} 行',teal),(235,f'每批 4 行    {small:,} 行',blue),(411,f'标量    {scalar:,} 行',slate)]:
    txt(x,673,desc,9.2,color,'bd')
para(701,f'总计 {n:,} 行，分区负载比保持在 {float(s["initial_rho"]):.3f}。独立程序读取实际执行计划，逐段核对行覆盖。该程序在计时之外运行，统计行数无法直接换算为节省的内存流量。',size=9.8,lead=16)
line(X,736,R,736,rule)
txt(X,754,'离线版本 1fa1c11 保留原测量内核与参考源码。可在资料仓库运行 python tools/verify_submission.py 核对。',9.1,muted)
for x,right,label,url in [
    (X,187,'核心分支与运行说明','https://github.com/Tom837666/spmv-core/blob/course/hpcg/COURSE.md'),
    (204,360,'五轮原始数据与汇总','https://github.com/Tom837666/spmv-materials/tree/main/results/replication'),
    (392,R,'线程分区与向量覆盖明细','https://github.com/Tom837666/spmv-materials/blob/main/results/replication/plan.csv')]:
    txt(x,775,label,9.1,blue,'bd')
    C.linkURL(url,(x,H-779,right,H-763),relative=0,thickness=0)
C.showPage()
C.save()

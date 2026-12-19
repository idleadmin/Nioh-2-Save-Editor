"""Modern Nioh 2 Save Editor with Storehouse, Inventory, Weapons, Scrolls, and Stats."""

from __future__ import annotations

import base64
import json
import os
import shutil
import struct
import subprocess
import tkinter as tk
import zlib
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Any

# ---------------------------------------------------------------------------
# Save file layout constants (padded space: PS4 APP.BIN has +328 leading bytes)
# ---------------------------------------------------------------------------
PS4_PADDING = 328

STAT_OFFSETS: list[tuple[str, int, int, str]] = [
    ("Amrita", 506064, 8, "Resources"),
    ("Gold", 506072, 8, "Resources"),
    ("Level", 1853700, 2, "Resources"),
    ("Constitution", 1853708, 2, "Core Attributes"),
    ("Heart", 1853712, 2, "Core Attributes"),
    ("Courage", 1853736, 2, "Core Attributes"),
    ("Stamina", 1853716, 2, "Core Attributes"),
    ("Strength", 1853720, 2, "Core Attributes"),
    ("Skill", 1853724, 2, "Core Attributes"),
    ("Dexterity", 1853728, 2, "Core Attributes"),
    ("Magic", 1853732, 2, "Core Attributes"),
    ("Ninjutsu", 1854296, 4, "Proficiencies"),
    ("Onmyo", 1854308, 4, "Proficiencies"),
    ("Shiftling", 1854320, 4, "Proficiencies"),
    ("Sword", 1854092, 4, "Proficiencies"),
    ("Dual Sword", 1854104, 4, "Proficiencies"),
    ("Spear", 1854116, 4, "Proficiencies"),
    ("Axe", 1854128, 4, "Proficiencies"),
    ("Kusarigama", 1854140, 4, "Proficiencies"),
    ("Odachi", 1854152, 4, "Proficiencies"),
    ("Tonfa", 1854164, 4, "Proficiencies"),
    ("Hatchet", 1854176, 4, "Proficiencies"),
    ("Switchglaive", 1854188, 4, "Proficiencies"),
    ("Splitstaff", 1854200, 4, "Proficiencies"),
    ("Fists", 1854212, 4, "Proficiencies"),
]

# ---------------------------------------------------------------------------
# Unified Skill Points (16-byte stride @ 1853744) & Proficiency (12-byte @ 1854092)

# Verified by binary diff of PS4 APP.BIN vs maxed.BIN:
#   pts_off + 0  (u32): Unspent skill points (e.g. 9999 in maxed.BIN)
#   pts_off + 4  (u32): Bonus / lock points
#   pts_off + 8  (u32): Spent / earned points (preserved unless modified)
#   prof_off + 0 (u32): Proficiency value
#   prof_off + 4 (u32): Proficiency skill level
#   prof_off + 8 (u32): Proficiency level cap
# ---------------------------------------------------------------------------
SKILL_TREE_TABLE: list[tuple[str, int, int | None, str]] = [
    ("Sword", 1853744, 1854092, "Weapons"),
    ("Dual Swords", 1853760, 1854104, "Weapons"),
    ("Spear", 1853776, 1854116, "Weapons"),
    ("Axe", 1853792, 1854128, "Weapons"),
    ("Kusarigama", 1853808, 1854140, "Weapons"),
    ("Odachi", 1853824, 1854152, "Weapons"),
    ("Tonfa", 1853840, 1854164, "Weapons"),
    ("Hatchets", 1853856, 1854176, "Weapons"),
    ("Switchglaive", 1853872, 1854188, "Weapons"),
    ("Splitstaff", 1853888, 1854200, "Weapons"),
    ("Fists", 1853904, 1854212, "Weapons"),
    ("Samurai", 1854000, None, "Core Trees"),
    ("Ninjutsu", 1854016, 1854296, "Core Trees"),
    ("Onmyo Magic", 1854032, 1854308, "Core Trees"),
    ("Shiftling", 1854048, 1854320, "Core Trees"),
]

WEAPON_START = 972040
WEAPON_SIZE = 144
WEAPON_SLOTS = 700

ITEM_START = 1072840
ITEM_SIZE = 136
ITEM_SLOTS = 900

STOREHOUSE_GEAR_START = 1195240
STOREHOUSE_GEAR_SIZE = 136
STOREHOUSE_GEAR_SLOTS = 4000

STOREHOUSE_ITEM_START = 1739240  # 1738912 raw in decrypted PS4 APP.BIN
STOREHOUSE_ITEM_SIZE = 136
STOREHOUSE_ITEM_SLOTS = 400

SCROLL_START = 2703488
SCROLL_SIZE = 248
SCROLL_SLOTS = 48

EMBEDDED_DB_B85 = 'c-pMJTXWn<k|q3C((0jS+H7f!`(<7}L*OE+B#Ii5RWj}DK7b^cMCApXycCOC+yDNZ05VB<Cc-0tTI+{uN$HM2Ai~4L{rK_!^Gm&}R@-0x<Ny2;x<M@eyDnGNFaPn&_ojKM*0Y<JX7ljN|M+G1`rQ6)RX#WCU;gj^_{GVD)BE{Vy>4c|-9Odya#ya)Aqn5f!k)yZda<8<gv6>@|4|PKSbpO5A5pG%n^HZZ#EsqF&qe(c<G(HOgrQ%@X_BA)ntuT=CL%w|Rk>@_Psn1=KmWOAj)I~;tGCUfoL8%Ivmg3#Py|8m$2ZmbkA2O&au~SI!0-7HMWGj;&C~U^eB7_A!QZFJ`S01!>}GENGvAi=s+@h=uj|+SVo<<ILVwgk5>A%&pRg&{+qzosW@1@B48BE}=AtKY*=(Ph*-iOSzT*E4zeO1JpK+L>*{5<{t?J!&@B`+SYxiV+duVpe@Twql`l-3=)^>w8E;ob2NrEUHv3H!vP5SR!FPaL<`Dx8Vum8%w){DjKes(3_c894NoTbQ)`b%(EZtnNHUA0jUEpTG;@+Cg^x}FbCRO}RFN3812;-!ABHiNTjJ7g@)Q~6rXZnyi*em?lVMMO5VST@^jv#K7{%P10}KSRmSvYyr4l%`40{|;HXzOUDF^#fch?wh2`^8OwR^-HzB+bh;w;FB+XTdn8&+0C+i9iAks2>Y|2?8<rFZiJO$|Hp3L7x;$HRSz%G&<gtJ!T0jd3ag-At%gUEXGMSD$)dtU&eErPQA#5@Xn`I7{6zSKAHSBvljFo>6Mrw|%KXqgFcXwH9{B<l?1Oyc*=4z{?goct2StD3Wpbze+je$Uz6?*3PnPLR{kVhjm&Nes^2m{i$@vK@I=jNxx|dTmXdd&ZziWQo|J=(XM{b36g=I7!oGZ^u`lrb?yoFua?fzHA=1lu5BWwQXCh7-1280v`qUZGu@%6fHhbE5)rHqx^ecSgDU*rKJE4Ru;o4e#>&zgsF-A)^1q_r7*N|y9T_G!Px35w0Z7!Z+=uhV|`*(L0rJSUW1hwT*oLt-ue&%^8^{I=P@cScK2$v+3}PmqR6*{f!~n85-+K6b`;P=jrWNU7m^S1wxb1grNO{#LCfD~NNcR`a1*KKu*j?tZ~&bFq|+w29@u;zs3UDm}w4Zz0Y;U)mmDgI_zg`^Uv^+x@D3XohW}@N=v8+kgL1t*cFaKl`y?;K=9}$LugI_vPJPsd%GMP#?QmuU?x?wH};B*DFT6eHc1@XC>Q|^M<=01j!ifftAO9Z>6STVgEf1p6^+IPeb4fVn_Dna@M~{Z3j(U?gpnfsaBGA%wr*Z;?2WewPH&D-*Tgb_=NLj)4+FbeN?!foj7BO96uf$sQSi{JH#J@^Sn2Cw;~}U?a3)0<)&mh@DIDEY9pPq25$I2uz4zo;?K7)^?cZ<#Ma<^@<X-hO~K$ZI4QAS@?N;UD`BlZt?NIl!6lLx_Sv_VUu_L@VlqhIkCP$!_BNv#Zsz4K`4&IRZR@|{bi@(7*h@n&cm+wUjCg{79FOg}?qf!|FHZLn-0kLJyDRH8K4OZm`De8mo~)2~xF6xo)EDdK;#0Y*bxYidd~y$JeYkemn5cQB6A#0{K3lg(Z&@d7dE{FAz1}`FtJ%%|?c#=2{B?=1#+*5pNVC7Q#f#ACf9zua(7av6@%SI`o#nlA@N<VAdH1LG<&R#M_T?Rygk#F>qB`8q<>qb54fobb-gi<yH1c!*kZb#?-ZXN@GY1u{qDP**x@(%l!`eq<@I_T_70(XxtUvH?)g15nxyI3Wkj+b#e~?)H2Y=YWWVIg(gMR<wU+VeO4tKzEsR&d={l{O=8!1!H@yD8VdA+>opU<L#OL2dE>C5KsZmGD2<rXpNPx3yyt>o&stmH01q-0aChfnCNFWNcE?~Zx<TzP%Hm0xbt42Qf#-!P=*`e9jZceV73mi2u*_;2;Y{OF7h$D2|zjB?Z5HSd8MsiAzXhu=QTNsRHc{J_UAm6p3lygjU1y&OC#JmQ<l&<eiRWxZ=2_ZvBX*RSQGQS2@^B*)C>dbeA`5Nw(k2>$0@P5?Zz!3(5s6~5xuq1lu{kVYd<s>F@@BDkJkAnKutU`DZX5>aU$Zua+!_B-A@*AEr9?Ga0|)lPHo-4s_6i%d(24*^eEKKQBGDV^q!>^JHoo=(u<b48d$e@{aiy5jF?aIzqpe7?qZo(&`lo?$@-mpwJk%HM@CUE$SS8d2rXox<<$rW@=4YzXDg{V=gd{5&g2AV}1khsUL~#B$4Rw`##CA)(r$X?9y&X<<(Ojgj)`AtKL>=b9TI!hZd;Lo=wrqp|77M`<d#0f{0f)Air`dQ(9_^Pn)XVv@et+&`&*9Y>KxqHUW^-E8zv@!Yh3bft|<dOYFyd{Bhw0um(sBweDCc?pYz&VMhr+j6NNl}JdOIxU~&Ug9R%PDpgPa{$x}9{xgqjqI1pC%m$DSg8|}ZB;(bZtG`8AR=}VNrt;d6~YxMiO$IwP<Onj7p|QbBmsb>esS}>#CawI-I|vvA`(LUT;BipzP;qBB?Jk%T{b`EYSAq)Aqw(Z<#HvXN*m_A@{DfCYI`p;OqwTUDT%>+g|(2*4EH48B~d7I)8vVWWNdLX{*>ngoR~Q?frZ~6;TL=*So^E}qERFm5<mCJ6>9ynnc*%zJI1-yb7;l=jd#7n5isn$1{R5H{$6cX^>WFc7nu;Jx9<HNV+HcuAy;O&X6)d-fOzwl2#&}L*YMRi%43p{#MN>$YaZbY&Kve239*=+#ek0`!-`tl90cdq=CWBXUzxRLk?U~Zb!5z^WfF59^h*+i;6_;LxNtM&qw@8lKF;Of!~7zTMnov{C|19h3|r4MFPB?3F?}y3XD6)_2W0zHvW7LYESGFMTqeq&%y%kad&UI6BTJ0<c@c;1^iLCqf%iA0)9i07i^$2WbN4p+YtRr0Hz0>{7op!()lwzlT2Vprh2@{Gv+q@Fz?1voG-gbq%3UrJ@1S}@5%j12Yq_kqGK?ay;}^poQsI-Z&*7afOI0p53Nm}#YuhflgnoR+-(O@nf;RF9Qa{OdiJO02E|?#OBFqL7tBN5dHVKLf#1iVA>c>c=k(=tKSz~jlhY~v^n*0@qdO57wi3sH9vRbaTtv`e#K`|I7p?h7fp_juF8kQ(h^1-@f1i~Fp?Bu7G@0?!U?z&aPNI5=96MSfX?swIC-Kf7rP}l<(f!3a~<BRQrV2w6-koqaU@cSOX*ZmSV-1?_<JDHUpdjxf`S>aBz*>9iJU&oC^f60D(1x5sh8<FyL$;^R>`wJ}pvtC}LhX<*L7sN?&8bDd@x5{;pJ0!4<8OHw*;Z`jh+#ZPc3}->{(=-w;0c8OVuwlM=RFL%f&68XtGYJZiSFPp#Za7CnGITmi7-clA-?}dn&Y_-AKMDIAC0SK6mV8w{Avy$ySN*IsCKsCzhZWB}DNZ7VZ>2I=4wH+&swB{(8{e>RRoL`YWY6zZr0Ns+LtRSnTzU73P^k<={!?LJNnpKNFRGd`$8PA5rCe>dc;fHnABcuCHXtHF<qudu>jfu}c*$U@y>;Pkp329aatdv@a3iKLwJpYBJbW&>)Q8<uhu~|*ibshr{)Tv(d*1Z51`jMh_a`JoW`iu{svKUQWO8qwUu6uF6|t?n|Ckhp4;eFF2J_;R05!5(YyFdQ5}fQDo<pjLmrRS8ENk3TpPFW&k;<}=WR;qow2t4JXD<0y1SH#zg>CR=1@d<N`#lc#hl4A}3wky=<}S<me$!6I6C-3%-{37wa@91t_2K#i+iCQ%eTrGR1#nj8t94UiWf28cKGm-}p};FLa#S{QB6*oSAWPnGE#hv}UmIT#o%`8g;@I)UBtCKQ089PjB8!-@+hz_(oP-T%wzEs{7;PH!UZ$%wVi_@8#eSumc&o_!>+sjcWDfIK#59X3L4vxy>;)nqh=#3%N9yKJ5Y#=;j!&g_d}%_U)t^cP3nY9&^C*uj_wTSZ7tOz207>wyh7daz$&9og3R`QV+gpw(`tEdIZgx+P<x*!h?85G^-dn8shXcq~^Sq4WVAsvds#@-J%N{UI737j%AyGEMT?&12-8-OQbsIVNND6EJf@JusbYNy(erj+HT5dr$NP7@#3|gG|%ESEoleG2nt~Kn2h{T&Jn+W0)?>o_2F^5q=KJdY5xPDNA%Tf~kJJi>xe_sfKNIX_is0AVluK!f8>N`ZUkz3{}FQO=-pmY8$QaiOz-l9c6aN~-6TOCVL%V7hZK=ZjDd!)Fi%MN!Ld8H|_Vli%pUDqZ)-+oacR8?{xF%1d=-dL0^Tt+Qn`^4dsZ~ca7QcGE0PB8JMOo6Fj40e*aXLEJPq$?+@$VnF8aCHHNYn^~s7{I4R;v@Wz!z8sxH4pb=k@*3^Hp|1Qg&nDCol=)XDgegY57*^UsN-q$M2+ex3JOl$Y?{rTYV!R&B!PtX5E}NX-JI-aiJg?dwofRm*ea@=99pteAb0+V$cb_(<dKsPBEgiinWTccNwOHC!OvBvnV+QO)I~aO^D0AMUz_1`rl5hZ_k)w!G)Y_xrASl;U)Th(jjE-JDYOCVB|Xg?&u$Kp(&0Fq6`bAK4k_b9(o<P;=8@3wUh^W3mFt2fSJe&}o16Ph`FxnbVf=nd?nk-@3(FZeGH;vp<FGT7kUPq^W?Q{LL@iL{1OWD}YK@wVxG6<^kEF@2;1<?+^929d?l{3*kSp&;MA+3ojy(bw&F`A^tNPcX$Vh23f_YU3&IHD6gP^}s5^Ju%=#uAW;KGoh=UxOB+8H@%0QXTJeEmns&Xwa3tQ3|p`%Ms>CFM<fpgS)vC13`3{WY%qYT3jiNFej?>4%<67Tc>td@Gk`Z1q>#f9`SMVuz|{AS2g^>pR$iYE$l5p)@Ab+~R@{bu8*n6B3*Dqh4S9D7lCD4nZ;8RDWW{JRMM?>Luy~4gnp>sHb{gCIo_a1HWVkXG_*k?bj`WWILRDBzdF$Wk@~IMM4p;NG>3_KbP2arBLRRO4+ZN;s@q+QkTGbZjfebt6rNWvo%u@s_T8uUTyepV-YVvXKhmv7eiUn9qLMU+hNEr!9oamMO#0#X#us6$O!%nXjGhAx0|MUhS>T+nSdw=A%m%y9g>{sWwmKE<MU|M+*Pw*OA9wUBv3g~WX6iYSW;{8Skbf~=xKpWBvwfqzhb{YOp<;dWW`I#PDmh9cfb~N53y_lS2)XGGT%BSSulgycW7c6c{AX#5V^XP7$|=BU56Bxf3Md^xE?1J$Hbl;;=K9~<~gLK@$BH>WE0^MzoUF;ov30d|2$aVMEsPG_o&+0%!l*xf+S@&>o*^g9g%O5qM{si3hhzTg|7xbR7m3E{}bu2dM4N1hh~`8!gm9jtt{Vd82ed$mtLaR?PJ=IIwx18v2|L1e<*ulH=<1dft_3ZO&WlIaMR&M3~;`0u8+?iPD?p<`1iGhDS^1YRcO|bnJ+O9itv<w>Yr*v?3g5MFJUM<*flSf*g<^iLCCV-<+D!Gb*w253>`mLz$tk_aC6YQ#A^2>w?*ev4W9r>##sg3)X*<CVrqhjWTS78T`p_=106v^JGXLb)_bj(5TwTQ1|?2PHXF(+lK%xC_I_tD`KU$mREUu`(ONMZJ^`TK?0@1QmId<w_Y8XpPJiDeFs~bFku^i~eUfW$a|`mM>Y%i|Y@Qa$`Srco?T4*W?$8sX{-aF;rOV->C^*o9GJVKm)|Ffl-=*moPOlJ%%h#s{8P>mMI7bJM8Y>{7N&=qcUme#JHF)w<y?JdGWa;7~E0Xw;TF;LzbAX^-y~f-BQ&9>rCLEC!C+t4BV#`HU4x_k}gxG@N7aP9Ek;~sPXLA1vnE7zPJSWjFRAkN&GJxZ0@Gv`PU>t9t7IqpfKgdU5XHg+G2ALb@xj%+!A@kJtrUHaRul&oziQ|k|6RvNm!MNWM4tvI**as$2mMfx)$LL!3>4!-j!aNzOR)f#Cl~C>B;6f<I$^d(j4}dRtp{yWr#*aH0C~Cun-PM7Ywn7qWdq3@YDN%T*1W+=A_*5<yfNl)OG-BIPUvT*6*%S%>KeaPyXQYVi4Hco03W$Gs?pUzWj!V+S@`wT?%;^1qbMRCy2`^}oLY`bkux9T?aGI6l5Ymt%>Ou3CSwf-4C?7lCZ#6q2FO=w1UNQ>YkSw>=GYYnKQxlN5Nf!;{MZ%brwBo9`eR@RVMYnD9I2=BM`1zoC>bGM+^U(wWksm^jZJ<-LXERc&@<|q~qhPr^z}TIe2!ib2Q{#DnKDG~MDpvsYDn^)mRPqi~6BO8o!}m}@D|uVspYqqjCN5>MtRCh|IfGq9LMazG1pm~9p0GTmgNS!gk1in#1f&JBZhyaOw31mA#!RF}DVN8jLgWqKrF&jZ3);K+NShTvUNUR1l=D#|skEGGF)MJ+au$-yVaGiy4hX8|2(8n-S}Gh`y14C5I;8-R-^D46O!pAWBbEwfb=4#H3@ae>)@7C23yNCCjmg<oY-Bk7KqRRhAgCJ$pi>R^yxb>nx^L3Yn$KiHT0b2z@q4@L3+f-#5=lmaGex<)mjr2e&hT6mu}v<%sH|XDoD-0j!5O=H-fvl35svY@0bfbR_}%^}{xqNFYIVtR1iJcnmT&p(Z{NPmZm(yzm-*}}`S@jam4Er|{~P@1UKmXj6$vR49V1#;?qpGyKw(CS7S_~h@*|3|9w8e0q&RqtXli>?MFWQ*Nymt0g0MJ`5e-9Y>QmE*rhvzMoRBzJqn3o1`ctRLBPF_HM1dI(CyLtOBA>bt18eG5cWCj%7*UTF*p3qQlVGB#O9>B6jz23%r&@=^Bhl4SGi#HzYXs3vB4_G{jN*LiR&nics#&lz$C<phN#<TcvF@6eVPZELrLCpkSC<`nOAN~dnUkOSif~+z4w5dTLMrhH3|D~v=?Ta<)z7mmJ)yZmIk4n>zL(ft^<!*{B$t0Ql08lRbN9r3I{`zgX22he)_`9^(r|p2*KdU+B1$I+VX(P9G{fF9IRX*a2Fhh4OHY;GlH`gIX}tIfTBMHOd{_igr<0h@qN`X@{63=8S_LAyDBWBu-!@5U<c3=yK${0Ai&i=Ru0JY%Ym+SDEu!Ufi2+~9>l8xMO8_~BiB<}W5Kx0#6Ubrk-#soBCATC*2}%=yjg`N~20tY<QUBPbaI9}gY^-18msJlYBhJj1N-|Zdf9{2(^7rGq1OTbxCn!is#p`WLSE`W#dVkEfvnU*0%c1NOplAz20f*swI9Hm)1VI3bE96s-#ph}<5WNtpg6d%-p+HEWsW>bP$0nt9K)P>R@BlkJ)RL3_Cd~%jAJjj$Y{J^r1-~S5c%veCBiw+WW$tj@azrT~A);dFgL7kY+%bt6Yt(%*3n*591CT_!Cz^g=fR<8Vb^(~$X4}l#KXu3;Qake|d@DU3!pwJ60LDDP|4PX+-A0i}anZ-krkd}UpiylhVIBVFTt^!cej7tXYqidGq@aZZJ(~7qTq}22MITBeFO~#xa#STl4)3q!=B~wR`i?VeH<!QH%@7(GCH$Z^k_2&JNRrjBrzlO`@Z96*S6Ip~uAe1fS{;R+!?Cw1@B2G=c#7<T)Ha^0xrE{Gd!fVA69yy<d7?&w7;o^Oa;cvmJ0of6+e2UtT*f=>9=YUD`0}7zjA=l!#YZisOAr+w_JFwY!b|g149J@=x7-TTp#c~!GS{Ujulr_?P#M<4vz$iV<Yl3ME^Rt>g>NNi!p0L9CX~IXl{TL?8@Gk?hZ{~BaLAOC8cxg|+;n6lw974vheXYGvYjUWfN-~ewKE1T!NE}*ZQH<3#endKQsU$FGv*|8nLPoCEnOyA#VAb&<_O%#_u2)Q_+h~4`Ov(q^;;Gp3P#7xvZ@9b0iDh4Wc{7Kk<qNizRSH1z}5z<(a%oe0`Ty=w8=<Qh!VMMSdo!yQHZD*7B}A1c|;EMo(jXmB_^1T{tyhecAgNz&A0o#fm?%hC5A+eCeNkxaBsrqQ<vq*@W9O`jzBfvq;JqA;KlevPCXJAyTUd639ysH1~*xPzMuu~?;6Z3B*<}+VR=I%8M%(?6^tfQ<m8gxlQ&&~PE0DK3qT@Y4-S^W`Qp&J`ku7e1d5mxqx9qrC(w>bJ!OCRMiU6$h-6sabOM7sIW6G7YpX%zOw9>xrNR!zzCEbGYzqC99F_0lhBN5K1T@qeztIF1g){tk(_I{AgbLy-Kn1_cW``p-Au&aL1!k{+UV^qlf!UD=O1|K{2jd46_n7;(V5mqHIzZ?3veZt4<B`(wz5>IQfHaIsgV{v7DG9dq6_|Q%RzQyAYuWj0CNY5>!J+n4%tR)X@^U14uQwqD*HnYyOroycV&1}JE_06r*{BM$Wm&`o+HrKEjhAE;TSNZ8>4ghd)pXE@H@&OcsWl*Pe(Cb;(<U$708Fo4nMbQ1(0EefK-MPf(6$J4rzdPWeNIkNQ#}pFGngdAHuqGRPoketTw8A#rao>?icchL2N1zcTcKs(VxR}Gr4Tor%E+du%AN}2xeVw$^mUj|X6Sn=C8o0}LK52l0lfJfs7Vlb89Tjx;S6gqjzXoR=WS1e@pPgJB_CE{KAY%37bu2dIGIsIAfZVAZL98|+e^f9RT*q_!t_E_m`<pj63#=a#CT2-3eJ^UMnseo0+~A*jA=C4CahE6Tl8jkbWM%LBu;3g(I_f|FP|A{Gd%IVnDiK6-q+~#kL)-yQfKA~q+SpWb~rIx<5@rgf$!p`>)VThd{BY;+D1>qK@B6;wNLz!-XKhGdNxT(LOYPq<>s{wTgWyaT}8OTnP&Nff>EK#$X!ir(!AyiirPte`S5h2?!q&86{EFkd*lMA&}Ftz!!#f4?qar1b4o)0CT+S*WA`Klc91t-rNCZCLkdPL(%el3hhS=VgEZG?@w77$gv4hXP-B?IO9%nofF8pzO+xzK4CpZrH=K0YT*|VJ56vFDHX{Srk?mV5RmPT)LNAC8^K^1zDF<S{^l(}5l|wQ0^$Xhi=E(TkUKmDBuOAXxMXKv}IL`W2Orxt*gYoRfw7ijO8F7)KwCg8>F`VBpJ|)MN9a6jC0NUhMhKLA@^w%BKa)>k-Sqq!`2SfS{-Ka#6o5k?^8O8KM*V8C6Jdqp%sVtT)-yk}2N_-^j&_Xxau`ev80<#DwxVQ?X3iA}U7pt|5xWlF-UVJhbQ#%n8i26q~&~1x9jg5m9klyO=3XBae?Nsuvz<53_+JX07!w58mONf(tgD{N-L=<(|Y!Pp5&=F?cR^J-BO%CC}K2>5mqd;=Hj2iPuOXT{D9`o6aW70U~Y(R!{9LJ<4``5jsro$BsNVe?`Zf;jHXX5sIDIqsI(_}i+BFfnjnMYxAen2Cf2fC8ahhz#63JAMb+x}d#!dAws*%DEp(qJ5W^$AXw=rEpKJ0mQpM9GLn>=A#J4#hOg71JJJho&?g^u)wraKhMCD;R;F%+*@Vy<JBzYDUbg&CQDOg0(0_2#nAGxz4^cASab8u6))8wuBWj8q8dTEK9gym@is4N*Fzc5rLfcT|QA_=6FRm!A;3lkVq_#Mj2Tt@igAlh_>aE;q0Qw*JG4m(1r;aC+7xZHoJ+41vePe^p-;iI(w7=GC`==K_{_q%C6m0VK%LSN1L*|%bQ=$Y{F*MQ(*|832X&1g7KBCh-@XRg@J8N62g;5<v~8R)Zf1lu~!poboR_>E*;Nf-o#`&!GY^5RhVJ`VnJX8$@;!NG@%{}?4Kew38L#Li%=?R&h!xj-y@|IM{)BxMC<rqKtVfu+Sp$}ut-N)IXf?dIHI#CKOuZNz%Q~2g%&behTb+?ZKOY@=Kn;6;dQkjvHDXb#(UeR2+vbJhJgU#vV$?bXo)z}7R@LE0F+9b7d^#LL`h^UdlHL|2wglcda{d?A~Y5~EtBxWsS{=Sp_n>RLFi4LsLXSdi4$dKo;P)(qJ-pt#!Qs$Io{+ImAdJ~iHd2?e#}J0!kRo$VXUP3)0RJkRz7v2&@fI+oG2%^r>-a~@a?G+<%CW#aiSs`0va_@sUJ;UQAmS2Q@5T|6jLY4vr=o~L^)v|Or0n{m~70QAPlCisBFZ`o=#L&L=z_psnl%pin48g;zYTA8cv+3FbwVKr(S$gSC2?UvwSqf17x(SxG!!FAtFS>eH9}xZWI;J(=h^d>DkJGm}UojT2+95-69)Vo0i4|iRUQgjl<a%Nr$#d>Z1~K+)6<hQRq<2CpB<<wHniDMJ`^P@mPN=+irMfu~mR@lp0Lu75q=0N{8{Z7LH@9l$g(|p#0%<D29`2d4c_R5Gz^!cMvN<BC@}QSjqk9Zz5Ju0%iXl#7bQFv`KWw0c(s>cg0CNuuk3>rB0D0M{#qMx*$>Hqx^{ZqxCm$12CLEl>d+@HVWvLm3i(D;^CmUaURtoh=g|q=6PwGv`Kl_Fd~nd5c2TeAPi@*@Q5SYb_1#&4tz_7Q<)?rNphmYIJaj}!UC$rd|z9%Zw*y52DL(3IG+y3aC*^*khW)E-<77|(<CDn>L6>pJYz!ne2_LjXIxT0e-Izx42fvq#f|fJ;7T3f7BzE%T#r1uCu}-*AuW06X&8Z#AVH{}iV<^|kuIVAVHl@6vVo|k33w+=2uI*S()e_C2^jOO9?sMqFKFpaCvHA*Ze|S(-q;DZ3GdVu>V96z9<#gI?nPUtl+$8t7Gn|{KhtBLJ$6HfQ#8UfdNHfX*n^Bn>NcyZr!fU6p&;<<cX89HwNl~*zbhC~c;XJf!3bBJ!t8p3Fb&WLq<;1z2>LgY0Q}g#&g2$e5K{J273N0{$;O?kG50K85^6ftGr|rO<P1L>ka76~DVF*j_@0Xn-!sZ#j0B<mI8|egwGT;k>#3d*&?TG1FV6;Ke7h$0@>BEFEcUZEl6SMsoO*-^`c#QAeklz(H6wuKg41I@$5!FR+<;8)inL?!%}cplHZSPgxip+#FQ6@FdkT!#uS?rQ^;DQ&c>>ZxqpxE`ObF#Fs)3lE@gcEzw<TJ(-5=VKn$4$0^8I}UBi3r9P%)yKl+q0Lbd2ybDg6N%h^Y<m2$^IHRa%*^&d4U@^Y7xObD5>2Pwcw_^9xVm#Df~l=dlP0xnXY*rq>>e;C7WIZ6|4VL6AUcv;OZrh_y#KnJGcy^;MWJMTaEt`Z`7|#ng9H12Mhx(72RrcHJ0n>zFc%9)*p8o)PJUeH1regc0GTKFW{qCJW*^y$!(BmrO`e))4iy**q3Sm}?Z7&S{#vkw%p{Xf8@UjV|-K#%}d>12e_aQhvwF*F6d%GLR(P??zlXi^PsOEynjEN*H;j$9TG(f|Tf<DSDr4J@zvpB&6qKGOimTm<rit`FT^m8pk?8>7kG}POl}IKdiw#xI}xk^i+&EtgIqe48t_GnGGVQ+pc8g(s<P-P8P6gjDt?GC0Iq~W;pc<R?~=BiR<x`WPGe8B-`_QwUezTjb|Bs=f$A7F^g<Lis;@Im<LN-XLtxBO7J}5r1b`2nl$nVlflPTxd0D+ZBBY32-2u0Z=7~3a>WRYCsL#&k=#=;f|u7N`Pcq1ObhO5kT$=+2WA)T2uEb#2ya_of%%n`1kd^^%#CSGqM3aiBd+-gq2MP2F@@7Rgr%da*qsnB7NpwxRE;@>R+t5ho)J@%x-mB(Q@YNG+?KD`)kXd)nM{t22n<gfKM|}N<9RMJi&bQf_AWAq)ik2AD<VaN1A{VkNF9=O_<#tD>}zZ`$G|p*1H#6aC>s7fikq+8jM6zA<j0_6>>&llbC;2vFZemihZfp$?8{+h9bH0IaHhq)IGOZ-KhtAwCj&d@6pc8=Bl3aHhh!R;4+$*$ww_n*_3N@8apMmIawR-fV!UWm+9csbjd^h2iMZj6ag|6LiL(Kj-k02*76k9n?Q4mglIeXZ%=}?_^8{$9&|q$1gD4tSF($I&B#L2}#z-T|ngg-jq2*XDDNfD&c#GiPPL&utP6eqrIaOmG&-Y0|#;KkW(`zT(dl`EPVG*2ly}enExZp=NDVrr4jAu8Agi42T$!rz~<v>PU^F?MUhhmy6i3mO%ATyMSA87O>DryAbMi>@4O~wbCoojWCi2jo<se{T!*k0GxPMGnH)g@4<3}P$EJJYE%u2_aolc?3CO}R6`g_D+VCn}8Bbwsa9Cu+Wz+u9KN7z<`%OsCh*$aU#v|8u`6$9Fdh9m+y*RAXGkU=bp-H+ggK3_#8y1!JzTc{(@*Q`76m;lz@eEEJP#i=x60CYH?DMIxq_%w&->wPdD9opfpumJ>~{sP#q+`83O%*%K#9#3SnK&M0yGc;ZCmi4#qoC@*s-SJWo%)I!n12`5if=sNzyiAwBj@`{SA*qu00MG-}lD{8%D>O_gmn_4I;tjw8Qqg{B;WE)jXEoKj_!ks!%d1_Cse{?K+@`@@%5>Bnrc0zaJL}j5n*_iveJ9S0bG#@gqM!N{Si4!F#LF6c7{x?dG!z`QX9#~Q4Po1bN7THuD3D+v78uKil%p>6lXX-@R_Vm)@BrNQy#q7CbO`It3W#v;R%1R4wDl<tc?8(LKzL-2wfjiZhJIUX04~op4I8o?VH+e<HV@%_TF&EL)i9!H%vU}iXV(LU8Iv7r_`WN}s6$LnLHgTeS%bsk^T`~CzlV<MZ6_xwx)D@K^;nY(vvxDheH-R(t3S;Nf?|N=(O?5b}LQEyxaMBS@{VA9z6;mC~(2k4AHY&5@sm9z3v&qI>Otw+BH-anb)JCO~Prby7tf|ohO3*RNkFxA!`id&1dghiTCg1gvB%ivXlERvLg|X~l@?B5l!Bpb1!u2LklpRct9t5E?b)rzUKbaILbK|M(Nhl$UCmVAoox1fL-=Dhmz<@NF6evrQsqO*#BTo+nk70*9xfJ{MREN`|OeW(d%8RF7VS*%{OoeAVaWZkDa^IO6Ge>@4@<fRwo*Ll<ljL;Hz^KTlMmYU+a^NnGvZ)h=oi}x&9Fh9dqX+KPFbm2@r-oT_JDMD3@oazU*2`V5n4X2nr*6H}@~2Le=lYZHdUh<P#-m)}PbXJQCg=5%=>)L06U3A6da>h7O)kXA<P{Z6r|XO;1JyWk#eA~EnZ#)_)!~dsJoXew=EhT#3&L@x-u3d>n|vv@lF1Hdk^0kZlt`wASu#7E8Vb&YCnl$>!fYy2u9YUqWY65oCg=5>aB2cH3ggKWh5Nu%8|8V<<cUh+Je%xCSyQnGf$L8;=6OzJFROY3u;<FS5|g&@I7%B6Q00V~=1tz51x*mz%r^xixKljBZumX~Q{b@YP<F!k-n^BOu*l`+C~S<T5+v$+6d!?VC849E{0N2$K`zg4126`*(-P5o-OR=o{Dl#LN1o^~u2u`ki=1dNFUfES0rZKQ5sWnfZ4!Gj98=6+LHocrn|e{3mSs?4^@FVObf#8tE^SV+5F`WQ=F{h(G-lxOrc{wOw-!uU(Zv6QRSEOp{6AQgzE7@?lUHStlfcHrRhhZOQB0ftt{wrcjvRs@h4^MSj`ukX33%;&0OrJ9j^z((7(oDH6ZBAT5T@sjRnY$SIJQQR$^nQQ4~m;pAD%K_92ATol}n>R4I`?~gLwEY%ugUMId41Nk)N8eaQeP07!Afpc}5DZp{B3JoQZ-`^PG-m#9mLVkWplO1O<d*<LjnI&!cBh)AibP8WTY$5vi&eRA%lv5#ZmTt`T%L#7++?8_^-&Bk{@Mp_$fbx~J`yH?Mp1BI3*zL(=ASO9a&UCU3r+v(y_>Fv1lO!Qd+xlYfNdV_e^D>xbHy+Ss=VgWH?5@dPGbIwU`W2#7dhZwf}RmpksD2IF%I{fJ1@`H{VgMMx|7#&30Cp~GPf=0v^JgPOFhlay2lOxVm>NO~;Y!ep*Xblx*=MG&Ne;^yRY1pD=_!2G%%TEjyaabHipVHL*Yb2jO;b3$j8m&V**X-eYYLyAUJRr?xM<_%scq<u)&h;r2|uyg}6_WOgg%2!#OX<lRP(>`HDgE8k<L=b&Mhq*cMa;1_H27%I;(V-Y~Qx&uk&b}*m#nNk5D-`sNxLIX6A-YlMGN!Xj38}k6oB2VOMg}iBf)^+vb%d(nnR43r1eSDFF002<GPbo-udjCV#jvz_95u;@HJBGxx`eEvr(#TJDB9YhHw;s<C7(u9%egFd75k+z|F7k_3I)dW-X}rLo(gj#EJ$U1U&k2!`A9hs^C-a?b;x#6oBFRn!Gwe2rgQ0MB+T)yz&xZXvSLufh>Bm4yTgMpJ-WP@ax&FuabDk{5t4b>syJaR>Z>qz6EZ@+LY0`uU2=k9p;|`FsxK_{U`+QrEph~p>#p2%q&9}#-z`5LRA3y(^73H?<}`I-7z}C{aplibXLt~%et<>#)E>e$H!p~WZC72)*`&F4;k$`Ojq&ksMZBgF9pFhd(SWKE2`ewv4a<}UfObXu(LB|)%zcS^vwPaKjphu!T0e3$ij27{9kR2BRGG)P?ZndP8gY`vajqMfsVz=P$yBnzy57Q4RHpF+oACYh<VWNR^I;9<hgy;<USdoJfuQsH!!V^>aY*6xt-R6wg;?yaZq^7lf>qC)<1!~4(Zi~Yy;+ys^M;j~x45uK>}FWoi1<UEMf$;+G7iydlk^GwM~|25oBetOojYmrH=xIuZ73%P@_;6D3z8DrkpWd>3<!xN4-Lz>^(^V)Qq&v7FphM^roJ30$fYWbtw>C7+eFETW>>jd%LqQrRH!G#xXqPA+e~#lP&iplO|x&2oKs(cF(X+vz-rd1Fwf=)a_#Et7~#>SB+E?(VoW@o^_Q8b){Bn8*`U)^N?BIkWR2Z7K@gd5^5!R;PyD|(1tZ!Hgswk01k>ec<qioH<IQJ4EPN{G)dF05BM?TRPLc7Z&w^Z|%G@mu9ZREYM3#qE^9>HnH0A3N`p2t!xx~?Uq=hqs6~>vPRAHR0NC;k>Dlvy5*(7#AwTy_Pi%2~w=21psrEicIt~M0{LJtp5=8=drA!&;<EyiK8lvJ>t={ZiZ7KE6PP7`N(M$i%Z1lV&vB2&Ygkd~G=_wrN0*|=>FMDsQ!4yD{XQ)7+|A(rf1k?B->X}~KQ5&f}A2c3a2nImxevxKKq>xXjlieM7Zq~<QLU63I9fF5&R?m{ynV-Co~C7$AdsuAfTpLi5Q!!quLO<FTtZ`MdWA@8&_PsC9Q|DFQlu$!<gg$m=@#mXrZI!3s@nWG$t>3oVPm|VUR+tb<BMzG<XHV-ed$z{OFWP+Z+ai$hTC2=&lXwwOjsk}2zI+-OT48zG4__05^y4B0_$>l332bfwA<=es3iSmnNa?z#}TT@v=Y{#2iVrTi2t6PKV1yN2go#-%jt*Mn`0H;i^9Lv3_HcAxfR3@V&b|y0!g>gKU$w)-`WXdPUj;4~a`c^)bB_s`|)BAea<Q0_%_T-{XP!3LAQJ@%~eCm1DbTZZ=oX&$hy=XHmCex`TzCE=Tv54)-bSjbWO!cGeG@HzWY(>G;6_tp|^u9%$OlAqO#bgq(z>X(RRP2eVyfd~nnRg~mi^+bJRisnhgNUY7#_`VB_EbO06@fFgu-tRR^sP79;Y6Ixn{K20sh&BA^wO!u+;`*Yh2@iJ>3ku?bb=m#s*MUQXR2qOJLzOU$}aM$epKq`lj&3v&znplW>2<J=ngb_qQE~km7qst(|KoN&ztIS1{BLSidozG8!IZA>>l`WGC9l=MbT6nCF04nbZ%}>_RO=`o=Sd^#_41mW&8Qmt(Rx<)Vm&R`DBMPwI>^M^y!{_*8@BDWd6QXOy(F((#a%Zmgi4(4+?vFn*`etQ^PEA;!b8;qouDSqX+5KyIzty`DDtcu$W5ul=))vrPy^RPn7UTmC~njRn|M%2G5jWA*86Ta=ka^wtz!Kni#K96k5)J1zqTGPdO=iZ#vAVtY9{h&s;*r_o;cnd(TAkvefs6AeE$IS>7*XsnFIGT$6cWf5NVj-?%|?-)Pt(BYYg+CHP7-CF)Z)m2tUT?2=YRx7B*SH+p(%6I5${*O=EldUP)r)e1E!hqSxNv+a<iUW;;l(Y|wKnkox`UM48{&1+-4P~(V1Pi0c7LRZ755&Oh1$T^iStLG=A*RW`BH~aO%bQ&{~2I*E`(fnmJhfYQ)+P**4NU)g-M|n<aUN<$SU^n}{`~zFI#ci9ee;P)}@D;XYZC<|-lDNsu{sk7}wfV!ilqQQjLY38Q)>uTh`^}wkHF=zqZTQ=Ezj+=}-v>BC-&6V>8?buZFK0K;=smhKvwswBc!lP$yAo6It$vuB8Y1-YBDkgI#kglF_^yV^WUrd_!VniHill$X6Z;+T|BuU8(~~2O&l{e8K)t5P<hg>}FSF{;<^UQt+=PBaYjI`ig4jPkmdi#$3r&|1Iv=FuBet`5vnwATO^upIA{oDy&w!odBx-9+OmX-*$<YAOJ6eSkxF_vLVH|L*?Kb6$DMm*Sf9*4h@<$qYJ0@vFd6t_N*U<!5y2oPPZ+kPKFJ++ZcQ@s{h1iwGV-HB#>NmXfr}Fu^G!>7?g1jtET>+0`=tWg-4kcg43y^d<Nt=2pKm58}7-NkcLOoY3!6EQiZ%oC5z^A2|cXu$MdATuOH*ro(=_L@Cud`I{>1TigOH-4W+N28aa}AX21MD#hMGZe<=AW7LS+W1a)WHY~LL}9>2J(wS$;P;Pgw%L`gnM(bZZ6=|*XD+q)O9ryDEd@xOo=SRFcSlw*525f`Lxa!3-RZeGDei8Q6j}xc`S53f{7`JGvX#4*5erW92~r=Eb{E%$@S`=`bISg1wNLm=l#}*O$+rfeS7?+Ee(Ui`(SoaNs^3qId1P)H;cA@T>tbUBb;V8PkWGy%rba+W(Pb))?V#bEpXas;12QhlR0|9f2o@%BVj9XX&7sibYhd5&rI$bTrkQ79PCf!-G0~TuPG$)biFF^4|PxK{=V97o6T#--&dTJnp87hLPSMy=J)U-E=6K|uh$PpiOwu2<N`rD$bFW}Z!K*p|2VXJ?~CCW*gY9NFL6mR<JYF%!f^2q^Jq8PujQs(zHaNSMhrFVl%uSCmF^=x<W@Dfh@5c-61gC|*FYl6$%p#X+%>Zd*v%(-GvfpUi!>{{svhe5S{8AFI8Pzs2c(X}L<D^?l93{)n+?g*gHsFEF_2^~WxI8p?FgOxrFyF{q@~Vtl+(k4{THC9)%suU)%kxbWbM%L2V_-~Q4lQ5`;!t$QNcY24Kz<eBD4ScRL{Ou_ma^HaOCHzdQb_AfXohrRc6BXPM`Act#9#9)wb{n^Wl$jTP~#k@cw2u)ecj?hKv2J`ftFLs}&*%+u4P!eA9@aZ+<|}?5akc?M5MBc?5~|wSHEuk|^*f{pacqQ@_GJyp(8uT&AVjm@7X*Y!Q^&C0q=CXb86k=XV8s=q;eus-+x|GMw9&1_9s`L^N4bu1Ba8V5n8r2z`BvGn?KGO0_jo!b5jct#I{69BH}Vsm5Q}1SWG?{(POao*^gX(Z)YF4I(6|d=j&39fI;t?#lbUdX7kL?pDS!WyLTnWD9a;egIj~gX*U#ab#~1=7KlfaY-;@X!#Wldp;ULhXys?LIEfUk-t&BQ4x^S=sOm^JZ5i*pGxM~CFFHk{bvoJzAQSCfoRp}L`+saDkb)C>^E(Q;90fmGeUfDh|zyRJ;HvWS~Q7I{Dy<y$;*HX&nJ=D`megTdw<)OcL-HW|GPuzWRxrYa1^Np0@`C7X89g(jc{MN{F4z&Q<7M@tPr4F!eZhw@T!(_Jj$xD-qjDyj(bc@@)=U#;<ot<u|#=9GSfi2z(~30)&ttr_n7eNVaYtyvFV`#djsxj5LuAO;i*&-5ZK#I^=Gxdkn_?Gb*mQ419G*7UxVfPYrRIWtz0m}w0v?IxGC>tSRvUysYUFJ;8PE!+t|CGoBIVb#3Ch4-TFi*I?1RY1<rf9w9Lg5T2zbGDX$#{f>unhb;)0qkr=8m`Y-xvzb(N#B6sQcx>|N@ZyFV-6zUK8`k_t37>g$bX#sxQtRF`_9MzUKjkSS^d1o#kCM4W?^HM{>d|B3iRwI-|Bzk`HysUTIHg0UJ0xkJca{b$mc!?w<oBvC_{-e~cm!P0DRk)N(r?ApL4(=a`t-(})vUT=#DQ!lv+1EQpR*?F48Cpf2MV>v&ddV14k&rHaH^^7MWoT}8&AMX7>$n6-cJuru#4PGCr|$@-lRS?RrD2E9`xQ<knc9O{m990j2wYOy|0an*&xSF?;AI$mV7ht5Dr61~PY^4YukNai;ZQ9>kQMKunz06H<PFMc2MYuVIq30o(|HYi5-E8X)eJWF!eKe>V567-BJlgaT6SptSR>EMh~&PL)C?79qI5`1JJOKCYqF}|y&6qw>=KaWQBX6^JSDEiQA#^Zz@=yn`?9=4EdAqp-t@-!se0|NZW0i>!CkOizDO2XX`rReVzyLHdWwH5VNsFMHJBF1A}JUEl6Ht*RokbkjkVTDW2_nJFrt_MxXQe>2@28~^}}+{{1|BV{_J1w*ALQ#>cYt%K?|_nGSY$)*?`q>-Q3mm0(d@=S$6KTiOrt#+LB0+kBz{WyfR20MXi(QI;3v?H~1opX7;stdEmY`+{EI1nC<nOnazTr|9-Exwd8b7R(rxZaOUD?<R)=b&)3flj(eRPvWgxdi(6npYCjq}bQdI{S5@tmvW1*U3!!_gZIM3r*<Nz3mfT$=49MO0OC$f)K+ZYgbAYj3yyDX_g9CPeu9PMBCLy_ZbQ9QxSlEYvtF>=PE?=A7u30oES%fo7=aM?Jugw-#U@KF}L+G~ix$wv_uq<B@_k{@omxQS97mW<RGsZa}1hv_wmfL*){9HXhW8hWEyl&_ulqwkax>*NHL)c`|aCZ>WDpu?_U6P<)&VDU9YnzhV`Sw{Yd~nU#y+WMQ{5@|POpk6sCmDgjc0Zq8KO%a)!j&0zqUP*vOjlf0uPU4iGF@|9E^B$qQ=CV@_qgYh-TKprg5n}R7ky8|Xv9TIqKX&qKf7oRQcfZwAJ^N~&uy(lAF_J3MhnVlw140~GZHlVLXva0k6et}@BIGjubbu%#BTs|I5<yUI1nLVWza{1P;1wZczm*2?bo%8qbcPAhZHe<L%6N8t7{YK%qRU<+CX($uGfu`bRLnVl>ha-Y_{^s`VBCJes1VQu80WKO>>b61tscv0upCYF?%vkNO!kG+D<R$2@-^OPu=N7Ba7VsKke6L&20Uc*yMKC>YtHX#2LgFes0|fnDEsdv)mJMd-ymnXQrZdLT*<#PYBDdtEEP&D2RV1A806<Q2?Qo%-6uf-plK`;ll$G1xj%eZ<=Q=;*rx6t`pF>2%bflQUuIii}r(4gP-ZVyeK3*;fNI@+@+TiCrBP-&D)^7bm_T^TxOAoMFS8P|8@vv3&u`|f>30f{<FwwD~RDE>Fm4ZQF<z+J3;-N5N@cBu=6lkn4O7fz2%%VH{;H{Gq)lpq1bm(t*0FjaQe-%0dB$Ic{wR15E6!KG%+|A9qzl+#_}JqhSq!JY&RGd7r}CA!eX^-Bm|9@LWfXdLssyq{;Z|jiesrk`fAg#E<C081a9x8TrS$(qLBot=UFp?i*Nh&+C<o~a(eJc>@=S+3DFOTbeWMSr$jn3Gg^>q>3{BVKe<3YdM!hPy4MS0l869wt9iM2Y9pUISwACai<@;-E@rpLk3Q-jD@Z>5aP_!Fc4zz8AhFP93Ux}d@Z??w$(iP)g()M%nMh&X&rBvciAbUH*S92=iEthez|j{xRYHeNL~#X4$bk3vPZw9!#TS%kX(z~aDP9<%tlDgDBT&r{_PRd-buf~2C>3p9&hfALt9~iQc}UV|JL$1X7kPFIX2{*1n<dm_r{^A?sdVU&&jWDrssrS1B=`WAQZ&)razUDu;!ZZW!5=PAdTBpSiJxE9vPeZQ=R^VR<-T0DfM|p978W^>4+3vp!nz&?2YNv+VQLlRQ{O)AWgjNFvZbKGNWfH;lPf(SKwI4E0T5@7CAT0_@^e)OFp74Or8zm$^1m8{`4Qv-R_Q^%L=*5V_iu`;JDH)E9eyhPZuBD3{rz*-C2l2wzx<Kl<Qau2tzVuhIKKKDg0Ql9@IKb<46PBcNq*uh9`{(^cV<BEJvcV$-I1bpr|pNdlrOFqN52}<OLT7}1>6+H*FRPOK~?uAeiC>Rhyg+X6WEX0HDGef1^`;U2Dczx*juNyfH8s9HSxE6FQB)GE-)vWrOB&{kZfz&`}egCB^rp@<br&-f1(LHGVa{9wQ$e<Z38)v_Nje$fNvIBS#X>P>Ih<0?p_bR1Neh+IRp@jTh>;bo?b|h%y>3hAxVDv!iJ)uP2fXs?`$aUP$u%5oiqS?G2~S&a=0LRv6J^_lhx>?G?DgaJ#RLWZB;KDIV5lK9iAal;adaABqBlW9&pTHl3Y^N@p*s0xRb#zqsvYb6I=PM`eTm(v+1LQh~NMa-`dIemXWMQlX};s3^5tpknMsR$V1}ffCe!5zyYD=`?{=Z9D*i~hGR)jQ6SZf-<FaIb~ldJ5jGjJAi)`F-nUh0vJ*l<5V&ax;^4W_Hi+z#rM%odnJ+8L3F+(NvipM6g~^b8(t)^zwtlOY6~OE!%OfU;@uR@e%aceRZYPDw`GLSCqvFuY2hIXcB#5lx5DG8mfy;b+JPBWMN^B@CoNQv42Uv@6LbN7~NzA}JS_6jeoQc*%lz`3j1hImX?kXcr0g;nH*N9WVj)gPb7~6t$Vlg$Sj!hsEBaDlc3TKjWL5E1%PZ5`ijgh09g<?3>!fzf-O@H%zs9v|)eHuA#bbig-w&51d4o}H#E7{&xGGt=#1w&dUD?NC_U6<yxYJc7q^BAt2FeY7fQ6y6%(0JcEn0i~`_z}G>&CSM)P<L`_=%uvL9-~!XKoj90HX3f2CN%2t+S=Zhqr>2Mp+$sOvScr9*2tBZY#5g|J#TN8uSe5w;;h*u`+A7AnBTN4N-g|u)<@{T;<irUjcXbE=t2nw%Oxhu<p|<5{O+kB=UKaEOfR}lZb14wkhKU#3;BrwTh-aC(ZWA7AuG$n(Lzy1Lyp}i_}GU1&JcAst9sWOp)0xC>T-FoH^Nb<NMR@!I{CC9ZF$=JPG$UbG{;Oxc||Sjr)m0pSkli4&)b!Z4P)!KIT4V1Y^$Yq<f$K=2E!D<SH;vtjy<G6CzmIryy`zu${;PCv3y}=#JQDg;=x=z@JX57;fooI`+-H7&{pLWY994p%nAwr$nmw!6@WdY|G_R{^e)D02^|9Llv*Tf!FWaJwL|K}Nm0+Rh!CW$<nfs%qCrR&4S9JJc{d~wp3~Ph8iKGBf@dNaVZ{aye0SiDjb!75q^!s*8!7PU20eXeBOR$vVuYW|`~TkeQ4NX@ou>J~Ya2?VwUn=VaYGfp#eQx>EnvVU0jVw_BI{GNizOGtx*i|A9HGJy<cdJ2Va!nI$2gmd5vtG@HXfJ|l<4d#0)0@-r<)c-%VMOOz#+6?gA-$_OMph#U~){=;r`Lza;+a>JUbR~Mc%gQ7#+4C_0H60j8Rl%nc!^47+u0Ur*Ufu<Th*VoCFE2DF=rlB48cHT9!R%?Y<!7<{jVG3B*eADN|xXWX*JUhiw2O)}M}ofI6gmfoGPWin`M}3IPd{egaehMG75K`jC^=x@I&q{AJ(v17DUeTEUD^D#(^>$R$^@?6-QTI`H&d>tbY-JD@GZll6a~v%TDJwLUdEMbR{EeR0?Pl+bP95Vj`XF?zK|XB?O<_D9lWX(u5ex6A7}5=>je2^0=VLViGjAIcZeVh^5GEy0fZ!N(b~`_~9ypzsy6PD{Oun3I^mm(H2147Zv^fQ8FShKXjsSDRf0-&iZ2hS?ywozZ411c_0-tvG;}0TTt^uikh@Imx}kq1#HbOqqZ^f&<Dva8%`FCnUKD-qh|+DA{DHrQTl>q|T1W%N3wMtV!Cuqr4RL=Ak3#S?K+aAQ*^B$W0>|q_kVlCFKu5m&#J%7Tmafk~jzb>ZK9)56k97{zlgRO3VEnNDC9Yorgi+27E+)$@(Hgu^ec!Ol(kGkd|==MA282y=y;#?U8a5(4Jx?q6FdP&S3KfF}YqHUmJ$>)#$wwFQ!Z_vNN=a;Rz#BpeBoCWU2SPcEzAoGDR(vlGW41V)z!N;lRTXo#}SlF^I6$-;h$8FS&a?ELYPwL~4<)P+d(mXg!;S;d_KJv6^42odn827{`rv4tzq4)!Lnle0`5fL`iCTQ@-pPf{azzzq}ww`8A*rlB)KLfyu}M0>^mgc9+LB{4@k)fn(PW!HNhvIbVZ;(8S_-HYvqSP<h?5d<<8$D|A?-fb>({(RN=MgdsqxO4;xZQCu)r8=B12BEYT>uabN5d;7CWMuiN9pAv}t_ZHrTUH=h44OxLx5QwN^`b8oL0-*-G8~_2!8495ECM%7Vd_wXlHZeV@h4u-*FE-GzXZo#y<xkz5lA^TS57ZoJx04`+7~tJFa%StlLJ<Xh2j)X9SK+NheqHM~k%)=YEou;se>Je4p-UR&UV+JVE&Fl9UE4frPuq+nI=@IfV0mXgTbV<M9j@2aMfED9=Bww{U2W!C^BcKwc%mYgDz3rh_8BnF`=x>PvOH2=ezR^~Aotu-ei*9o6VEyG*i)m2rxEQ$zLhCad1(;iE)9iC(%n~kAf}}WU({>;U6B%BE#$QrTlYYjF4qHU2KOs{Y?|CT4_mOaCtvI8-oX7hN!i~?TC82IcbHI*P3-6zm#(^{V$<JO9D0H;s=1^B1km-Kz=u`0MN(7TRTG2y4#{w>$qH!AdkZ22Kb34*(ApiXw^f|9|AVuOEDE60zgK#j5yS*{e*G8re2XKlD(#BNY*K0oHgX9SH978WL3m&e`HOGO-QkL(m8V$y&Rx3QqAsDH?@^0m;%wR!F82wv`iuJF*ZL2$pp0b^*u;k?K#I{6KwfjYYw|htTxB%~T=?S}HAON*Xk<7t+Juo@l}xXl=>0`tX^jMw8z;~TLU>e2zr$qRMLD@6-bysju}zDCyBp*Lq13W;ph6vsz#ul0(hFjS+DZwYhqIGa_vNeJTeI~oz-WznMtSwh^<8uEaXrJ26cUz0PF2YeQ8k=ELUXwC-*(MRf^8op99i|4fb0R$v@xP@O|#-2<&vHvc~?Y$@23_)Clv1_G$I$-mE84esUi!q^LLWS!P}|?FQcT%1>m$&)%Jtm)h3WANnENMYT-uV8Tl8gq`+&zNChd$=YHEuHWu~I(QVHok!kEUX}6BMZuU_j7^Rs;P$ikCC&BP@$&bn@$#Y)xch$nD?)15&N-zsNji73<Xup(cBvqm!Cx{?WNo-zaSA*MX1p~o+PT`T`UseHD-TGv9IIV7z;F*gXdChLo52T))?mnMnaBp8^r4}M|*Bhn+9blV~M0A^F8_kAh(6-mA4HVf9VccATKyU@nu5^maI|;#*#VO3ZxTJPo$UYAm<Knx7FYr)O1>Ox%0o5fV2oh~_18(7=ZLzCbCUY`EEe%2{879|FOHmLAz*|crDbHILGMoE{x~&wslze^MLa|OU3hh<)KW6{ymyiGJ7nMQE$ZeWPeQT6raZDm`MC`Iuilvk)`b}(m7$o@ryT`Wwhf$Q+B<Uer&Yh6q({m*t6u-YVb6LDszc#AhCj{@7?8-T^5+y2s_iNP|89AiHm*G33Uppo)Doe3Oxo||7o~5s_wC0>Ov2)Te?c;jgLTWes0h>{_>)&M;85ws3bMLNVcXl2T-bk~fH4b9B-C7W@%%aL2pb^d!f*OW}#N<D8pjt!-VN*)*pw+6cXa_FMiEJuZ6kIG3?=6-7k+59vWL@Jf`>7+Nxw+pjpJ`Pu5q2YD;eT6IcP;(vDR1}5I0<JnP^t3h$;$a$xnM#H@`o#pk0&o;giV=#_?R@6JlxTlQ^!gP9uj-<xnhl$9}TtYg5QSQ!ImKVs3EaPiJENZaESapE6s5h(7<8;4#Z2QIYBz4xUON<BmND>?Ugh<&v%Hxt4vkwq$e~*D;XxFg@5!*rIY~i3AgNvWrc71AlL9*Wl9p#D*PM5^4#9EeezbH5J+F+VkO<z>Y0%PY&|5r?Dd<IuvI^b7OXvEzU2oydR?CoxLK-JVVa$Q0ZqMNeDHjl7wq|@TgDhK7zO%bnirhrUUBZz$R2>dRxiq}khp~Pqh&KhEFBB<Gte7%sGU9`@1j#=rIg{bp0}NazBXviq<Y0HCxxviLMkaM3=>95`7lb8o2)9?!0QSm<O?~ih~{ke^IG*C3&Q(xDVZpqHyv=el*GB5i|G+yNf$hN&)F$2ql9O!kY~8+)SxYaq-D5xMjRd+<Lh$2IvN<&riuzm74}w`z<qC<@@#X%b3%eg`mn*VFZ+s?ZRtf-?UWxZqqv&3gGeb^rev0i@|K=lcS%9akfeG|Mk3Y9DzD2Pz4r_Ye^ffd1c){)t=jZnNcPgvx6*hyejL)4OKr-Z`8}mKZ<~P0ADjf*sSNFd-Sz&`2?Z930VI2FRDnmj)puE}j>7M*RGyAmND2vV5$E}Uw$UvKZ^Q61g&sk;N;y%=V`m1(8Gbk1dwjLco~glb$+e(O7v9M%xJ(}Ngqcxs;ukGcCMzpQdi-Dnj?f;}xAF;6|C8)Y)P}j+CULS&(Mzc`%Os(Dvj<7lT5_!5L$EC`JPP|gQmY~`-E_no9IXK<U>ES7q$mhw*7vd?k(YJ@!gcsRE7@>+z2~^EQ->UL*Y{77eKy@cZ<X7Uyj+Tc32B$#1yyG_b=|t$o>t272w6ifH}koCu4NSE=YCl$FSjHQ_D#mPD~SvEwcI`{Zv#Lf!~?07TDh}ri?Ft$fDQ#*CxAC<RC5ykI53G)e&Lf#J;^U$A}_IkkKWb!sb1crB>J*H-XnlqhSiJ(F}}#D{fX;}md-gO@xQ~=p+~Ts5d+@;gkY|SI9LDWj4y;sf@nNlZ0eEQzG-<H!3LQLWi|nj8nW32-uNd8hqQ1rtO&F`cl?yo%Zlklkg8fUAvY_=4-b)w@lT54Y<!htT8QyeUWESmce0}iTLVn+<G+)YIuqV0%EzyACno(a4JRTaZmjfhl1-bilp&jP_aC!90hu!TMqI@KB_Dr+xNs)Zp{hGj<R`p}ub^j!S1faM;Gfw)D6ip3#w(KjSGO<Kv+^?HW*QBLYc>ViQs*ilO|#TGD4c+vQ?!knS_jQ)Q+JtO6$W&m_tIwB)~2tOH$W>S@u&eUx0`*3<wM}9+0UPpE)wa*JoHKk%Pn79bY!UxU+9MO+j56eVc8c&Mq&?~Fu=TSx60)wBF(^>JvPq8WfwNQS*pFBEY|6|-PAJlDuZ;TGRRM>JO;D~S&=I#=Md`qsSGoV+|w)ov`WQ?le<Fo)of3*H;)}NmD}4%EzO*~$5xdonM~+5RY#JFzd%bxa0jZsw(q!}&gdN)cH|Fp<<!Qu=AAwv;v_59ThfWFRD&hlz_v7Rc4*-uF+gbBqx@32W`9Y-{8`J?tJ+*iq<JgKDyf>{LN_^tUQ+cwXiLd!(ehH9WVkI?_u;#Oj4MJQMeVW(Y~7anv#ScZ;Zh5P9!m4c5p=^9O${!{H3p}x?UHAWYD;8(qS+GP<VzvZ0`x4{(3E#sSMye=F}bf6NEawqVBtiXZ4UCs_K#0xqk5kt)6EHjY!ZVi|A?$dt#odHLUS~0rjjH&E#+~k%t$zKs5yzhg423eZqY`rqe)W6@ksgI8<6a_`b&PLvX&QM)mOF%Z0SVyrg<t~OHFt@Np0rwmuUOcBH}+Hkc9vKp;8mMr0V)ajZya8cRWVLC7OS=Q-MU?wz^X(L0wR&R$>-OD=Y$&J<;)9(&53&LQ+|2bMr(nZ&KbP7=(QC`fiU1oid_KV2h`p7L{T5`(4Xg$Am_3sboHGv43bJ19{z+fc#_j15szxK1gKcrct5|9Y$lf)MN~GyT>KtA8=*mtMV#Q!sjz8v6~uZ3wVMg3{JNXK6O{p(e{8<CJsE0(@`#0JHWg*tdhhd)Dfp2tX#BJ;G700rwocG8bEUcrhECtj@@Nd8!6A3Z-jo^KV`klS|;Am;8vOX%4}{Ev`GJ>EB;*;%M0ed!L8-CHCB5_w_Sr&1|}{nW|g$%;y38;r9OrdCt@rEQh|+(&$fH&A8qBb#AR>Q=o?R1%(}g7exewpyQHvRJ<46?#Xcc9S8n)ERTMd6^FGQ|({4!~x@0q>Xpu#jmk%=0fx6m82{7?P#)fBgCHq>+m*I4HuFp=$ywPZgD0|L{hR>2@??GnAWux|8HSb`Gzz3@!Ek$T$qxORC4Fj7wV16J~Gw)asI3>cf8KZT52RL`zn2=GC2=35Ecwe%{wDmlk77(X1T7H$z7@&&)aATe^>6|LdE<)ppmS}R#&_qC*M=1{nPKQ^Bh%;U-YofgM@FU4{#+*v;G5_lxF)aA4aAHxHrg^g<p)J`@_B_tuUuAQ{S@J9kgjA82AjlXkUH-arFuFGA>^#v+_^Aa!GFPT{Sq)a=7+FF_hnqUg8(puvN?SC1SSc^5BIOQ>E=w%y4N<bX)vcX4V0?nX7M9cr^y8Fsi8siRV;RGtRU*8K%;H|AYwf3mV_+&6PgdFc^CTGJWjY;a4OpoLON5*+eBR-dihD74D3#cADCTOtGtv~7`iLIqXC9mDUdZOU8byg<_Q^5#{%_~WcY1_anWz1(9MC2aiN`vd=Us_U44T6%O--NH6CkI{c!!6^qK%@l=m|*QWmYTG+>{<dvCo+5v;LfP!v_|#)Re7U>06}S^Ob!?=~W`(zK*_qG5yqG%q)FP`|A_%f59v|S-{`k@PEMf!Dd>Q%CKL?*n?{TuXk{GYp77d`_USb@eJe@Yb`?-eC#C8U5E30e(tei_fpAP8i%>+u8;Q1jGil0$^Vo$^ed>5jks0QVvF48ZaCXTb!;6ZFE|Jsch?<dsv%+Qwy5Xu=TW@8c~f~=$r~!*!-$n$d{WlhxrtwBt{M_IFXKI%W3c@n-SWcE)Dbz?vzcZ3S)%_xce>ikU0$kRJ%|KzY65D$c{oI0WRC2zxkD;RrOUT1E*JzmyJ~jLT(wZs!ehLVYk7Ua%WxM=H;n@>8nyn}RZ1R->ewJhlrk^VexvQ7v7IJJ0i-h*UjPR3qWQOr@AdYXjn#!|#=P8B1010&6<1%LgEU|q#_oC`@z<9n6YxWbJK$WLx`W}VBP3biGheyO3%BLA$}a<cZpPxvqUm)hOQtz@)n~7iZPH=8sCkz+4!QN3)E9q9qMPcW1-F)nfGP{HGN1L6WaGKHJT0WHSk>xCsvpIiKabX$$Pw*i9X|J7nU~t!#o|CD^7g4XT~5RW=)U00Sdgw#bb@ovorX7yw8I)<|1YI%O@(QJ!INc3<y;*^6|o=cOfo930G5A{o)`)mu(g%PqU~FZ^#sEnNb8riCMF9iOlC-6ecCINA~APq0$^rUzfX=b;uB_^cib%Y4_#)a^D}l5IsA{#ZJyVt|Gr@Y-T|#hIL}eMbNQuU(EU?=wB!M|6!tP5+t&tuA(Z9rl+^@oVzaS*X-x65i<+}!K9|M$h|4qbFBd3F0$}1wjz{*>RV~XTWjuvLi5-{!z!?*0CaAAPi3A2soqinL5gc(oz(D~M;0*%(^R*`~*pn=+mg@&uc&IYTj_+$VfH3w^H3U(lY{+~gSLy8@VU0C^IHZxqx$nT%FC=y1Z*AU5f7Xb^PPmK-j3_H_q4Jjtq}H-(<_4@WnsK1GfV;MpYqO)%O8i)tEBPJeBFZz|=WOq9xD!2h<$l~CJS#T{n!`g|wB*Q*60PJW%-nv1CH|wn0Q1JY(JUFKV2p{(Z_A>xTS?`_>PZBbuerrH{waf$5?F?1th7v7mhqA4j!u>xN@022P$b{O0aD0qN-K_;AmtC-<$jbM5wubTx_~nm*qdsBTcO-SKVhRDN@Y<G7YC9d@@&%<w|#AtcfdHXIq&mOI9Q@2Lmp&oR?YFegmXaZ1v2N#Yg=^E9(u^5N@Y419)vzem=(fhoqHV0`r|Z<gFvsPE51^O7$P=+gAZNS?doR&?3T|(fpFUc_lM*uLH<GYDoznGAEzt1(WnRncZA&R!H9VE+Q{zK?8~IC!<wg8_!x(SP3lo5Pl8Yrx!l5<RQ&ZVj56*n+^nBBGC|JYa~v*Fg+Fc<FSQ!%1=u&|ap5dpx1lU#qviflYAJFqLAomUcO|=HVvAktKs-M2@(H_t5AX>#C?GP21BA2=r~Esu9@@A3R1aX@EAZCp{lCP^x$(3N8|v>Gb4atI4c9jKOZDTykHMJtU*V_01gU+`Sft#gvit+?9(P2APU3S%6fh`gczNh2$LNW(FlOO;h<`pPeWH|$(7yL|V{LF8ap8Em%{w9--fjhK$m)Y6LSM^8!D}ff^T63Q+m=v;3+!5pB7gy8mIsc?<-;-Yk5TCWAPEQPx&?*Fyjqbu-;=eLa4}cewhUo?iJarI6o?oxb0cHW&$t(`Rw&H4kal;sZ`)0<F;d~OdlxhukCKj((coqdHx3|YV0v1FfF{HcJ2smT?{F^{?flBn`WJX47tEK6QtsUR-tlU-P3hNd(gWcX4DUhu#&f0Rx0$<o2QgzEN89GIQ^zQ~T0Zu;WBeQF1+g=~HP02Fz9}r1IYYZD*_KXBcW#I*<18mW&JL+!iJ;oACDv!5#Bd8g*EwzNhdTBIXUwo4a*qCuWPq1{WXs%=ghR)6p?|n;5AwDRVw_T0Ym}vCYTAGkt1C%FV5W<`E}Yc!tF@?CVV0zZI`nwdi~~ycRq@d$J20FZZs8P#8=Gm-nX)iS3_sON4Ndc9365vw1ux;DziY&lLGjUH3&D%EJLxuY0uJMX3;F%MBvq~NHHT<y<-%|karX(!5nOJ&%LM3Qc%tBr!XFZ0UQ5s%%4>EYvy)f^R-K)5)^S~}Hzjv_jD+yn^u(blh2|z4Iw5x>Z|_R1hCJl*pE%pMlGtR0!Zkki7leG>guIh~ZgxsCI?H2|Y`E^pA_FDjj>Fg9G(RPFSr(tj5C?)3dui2`MTMM;eSkEg;OMDi=27M`gdN!2b!D-5-M{C4RA0y8(09pCiG0%(*2HY;;J1fH9n^L>bV{<2SQ6=2FUm!!EQ$=hocXRT1ARTfKYvms%mKP(9c2rl<^0c(!<LHrXG^s>uU<=aMlax?#W2y2GR66#-0v=zAxI_Ezb*fLQ2Jx8;DYj4*yYc%Z6VRt8LAKW)Z;L_*9e3EL#8(Y3axdZf3&S<F$0_Cu6a+dL+>|G(WtYL2^Slb>l|adMCA1mG-XhB{fe3xO>I!%aA*D}P#UdeI#=t0<X-HUV2-$)a2Q2CKU-`7!=XKoPB-#q-Lk#5pdyXu5!#~Q5k+hzjqQagd(&S3tYnqlz5Fh$jf^7B!kpS#wi3bPvc|uofZ(DlAkb<;r}><_Van9~J2M-nsffJ9V8gO1Xp!jYmRMl}V4G^k;rIr70M)>}2bCuYa~NH|%EG-2!GQanHdy1QoJBtbk5Fi~;j4uT*ACerD@fI~GaNB5^%b|s-|H?}iTWPSXZCY0lGSnhzxTIcU8y{D*|(CGxl?#0dHxbKtWh!pCk0n;SuERx7_O9UT?D5nPOQSL)MI<7_29I*LBO~LR~7a=sy%dC>^NiRyp}f~)KcrVS(tN??JGb=A4`K(UHEyRfxmU=Cv5>*>T|*7A7Hbdccg**CgVV;$2iiJl5Zxpxi~S(CE8$(rmEG>Lx%%=u4T#a)qc^a&&{OZ0&1tz$_)m+@3=z8UeionP6cchjBWq+3bQPu-$+rFe5@|y@UWK+;;KxD#ZNhxlytRAm-{;<o;r>AWErS5C0b*R_=C#)r6Gp^yhVUd-n#UTmRls|pNI|jppYv!|3n-L%!+e1C)pAKJspUET96JGK#I~d(1M^e9$Z#%;OB4ULra6&GIc2(S`HG1PK>~6&Xt_29I`e?#eVyzr#2&~j9hRbCh&10a3KTu9~$MYKTNqR)f+BP8#_zAB;i8A+YXXopvg|SnkeM<{%DK47>+ML<kH`$l#}s`l^o7@xk6MQH%OUre0^%Fb^TY{vr`#y<?=P(UiaPRDG!@R?cu}vv&9SZC-bPJXL-Jstc0n;c5*Ibd64IQMPG2)*R`Z~{U-m04Y@f9XX4rxFGz_0p$Xif;d87DxXD5j*}+{ip3F<Rebl*gMJbE0)d9`K=CHPC*w+%`0IKw|=721j7jjkUOUeE^X9t47Y`_+VJREA5Hj;FLujGwl=ADi`<k-0_1Y=tYB$1bg!Wr(BL~eQdT>FzgUMzC1>N8(f&j+^~{C(>MuggyouBs2+8D4=yz^&j}@{w!SpdE0$55EI(dTeYf6MM{50Z5o@Hka(5^sNSuo96v&wwR^u_rxl2<HF%;Ic2CuCeC>!o}ZeO7co;3Q^KnAGexHV_m4>CHZ9UjGc6v6_WTuXAlvpU?;BlB=9Y0_?qeSp14TAlMhRNPy7kOJ*73qCiVN;Od2Yj$iXxYT6&z_g;W28gM<g6>i)qXk+}47xLOkG%H7TNqi><-Q+&(?xj;?_VB{6qlD(~*FuK_BkG=mXgz+DD6vIpe>&DCMC_?06#y!>HQ1_y=5miv5a(DaCh8~Q%Sr1G2e`6Sd=C2etVCG4aNq>5Hb5DW@Ce73-iFHXs0t{mx5Ms0BO%L}$<7T#6O-=%Xd(*?S;iYIuoU5=>bbAv@7$%9aT#NY31j!j7-;@aLG5@x5l<>d+Ig|{7Kr1M=W^E0_fSZb)2%tUkf1we`gfBlKbIu?lf3g9>#90@fk7ib2u=~8%V2C!5Jg9<9-KTxao_^3=$yUa?>|E!l6sieGUV_F(rVHO!#MXe(ALg%XH&=6FbAFUcM<S>T^i>Q66Aj^#wj80J!`GLV^*6JxNZt=90NHQ`d>$Lz`RbqDo?q1$vKO_)S$C-o{8!30?>Ih42K#uVzk7;oujv?q+E-UkAFq|w-HOmVVo5@jTMHW}<RZ0$pb<<|Y7xk+ya9!9O8|ck_xq9AjTa>4Aj@>{*5Fl?l59}4tkGSvMIn6BgF)lc=o`e6!5@)hd#SVD8Z-eLmke3>Xz-0$yd7LE|0F9SAl1ew>5}W;cl^cZhmDyj=AiDZZ(AgU{gdU49(VT8?8Eqxq8;30Yim&v*gZhI+=$Kj$jE>z=t!z%n5`Z43_5KxTVr6X=7tuYexKAC2w8mzNfLkkQPqjE?=$OR3=je~y0_k*RI)JV7x^4SPwJi;0EL66nWOO;cNOiE^7Fxz?$uprvBf_$=I<hECv{Zf)4{!2XsN!cf5_)vDjOvH}pn7$Q#l-^;!T3fqNgyfX(17Lg{?MXAxe;8>iN8dI73A9Gv1uBc-1YOqHd;a&EnK$ch;01QAcdpLHs^(-4aIa944&>XD`GZU@#irj2xcrj%EV4MRM8E(p<y|S{lmkP9&Ew^{%`Ij&K7yr+jh=$cpQhz@89fOPPdzdWW7}T0#?Ei5B2h!oG*|UTo42-Q@~Mdlw4DO#^Js|ma>z=Eptb+WAq@;>+t&m99=vpzsNY;Ua@Z-b3K;c@z}C098?R<!EK355A`kYCHLzAjmS7kMZpz6++aGoi{X+l=WrsffV>;iHyQZ-hbAxShFq{q(jXn;{$?3L$15T(Fa&&LCQJTmgIkR6a0r~YE*zYF7XcTld2`P>6)t<TL*Wb$i$+J-(1=?3shMlb^w8`zHJ#lq&8ST>f?bn2l@maXC0bdh#TQm+;B2Vxbv8#9bpv9+MVoguIYtG?j(@dZwRbx1G8M8gaM{sSHce$q<=NfYb%oXGup+zQ;v369j}hqEzh^);?PmLJ^-pCV88){Am!K`9{np&6o74*1K*Ozcxxjj++zs5Za4p-IR&9QdKe!7&(<ZhvBvUpm2fI2$9yqiCGU+gT)9ht;6fCrs@P@$p^R@by1&Ij!Xq3MUY|=L4L-TX5{B0V?{S9_iF~1ER(t5CuAySP5^j)MCE|^plKLzBYf35g}9MPieuNtaY5ax<2Wck-B&ACek(UlY_e(P8yg^y8G7uRd0>QInwhY7Gg8wnV?kzG&wM<bDnBf>Fw+x&&jG-!ObQoXH9Pn#bSyCV5hJ`r*{B2u`HM?_linQAs;a(kB?dX?nRyIw2RqhC7tu-lejRfZ8&3(X<n@9#1mruZpPQ87`D-m`c>+t>;%Zj~RSAgpPhWdLOZq59$uJ3t|XY#K3Oiwg9+I8+V@W0h1w9`#;jrue;;B>ls%%VQ~io2BHK$X;YSYt=wfYWE}w6IAc-R0GL!65Kw}u&cg98u#C_O+c+ADe%v|^4o<OL9e_mB{a8E&5cX$6{3ETB-M*OzS=^$m_kw!c`I!YinkUE)eeHQPAogPI_{TEzvDFB5I!*(2Xwb|o>c-4ftr88f_NgeTy*(_q(<)+E45M1CvBE{w^v#T$0a$~>-FpYL8UgQAo~xm%n3n_&-bSa&H>26RL0GBsL4k}Rdu4-4q3c?B&ljiCgfHDr}RP6%ZcV*z4>C7!m{44yQ(*Kz5eRD>KeFfOai#m`|tg^e0ZH*gIh;^hDA=$|FqY#vk_%jpi3+#mg>u1sW-K$v3Vf3*psu7Qhn{2-`axSn-7;9<vJksARpI{ARlQvYQP?=X5O{P=LN^!60J%Qw_~M*@6Zl#?Y*?4KV}6(kM!<1q~(-H9w~jiYBsXVo&1Svms1WwfzLZHl_#oW(fUrDLNaLt5*w8OJ%YdNK>-erOto<=vOIAra^?YL!2OT+p+!O8Hsyozq#(JkE|lCA6ukdV@hG2|m+L#6jdO6l%dnP4)OJbz+&gOza9mp%Vfz6hB&`+?rH%bg_c(54JLJo9t{1gPlYw3+RVQf`q__4DX(hEnP8`$L-&o~{2uUbs=Wps~EGFe*A7xlnZc53}cI*?Y`(D&xk~KZ;7Olo8@q~KE_SIbP5w2qNB(y`rr3`W*SfMg@F~Kb#V-R0nn_btnO!w*$snYGmu(YC4K}0`FPfF%qwU6{jvgH$+5-n=<NcqFykpZcQLCR~P7qWcfe9B;`{$qv|RJ*SYgq)CI(643a!ayvbH6Lvn8)qg0^D?|?umik;6#wGJvLbHgZH0XZcv=fuCX4h3+y;!0lgJ~|q~}NTBx!gVfrQ4?lSZSS)-*h|RBenv6cVPl>z06&8&2w-TvN(=@P}zC`iAdg{~+o8EC>mS&XtTH_T7u#Po01yem|i$eKGv(Bp`*Dw@4Sf4(kkU0zSBu{#7;nsXY>}`6M?P?$>~n4QqBo0`HMbLJz~5i-5#ez+n8;P$#ed<AQi&v}C70+`x_KLRb%ffY_m#Hkj#-TU0GlWMq+jK|p9#Grtcq5*9^gZmb&Bj<QH^L&+V#8P=M{6oQBYV$p9t-TSGRkPu`d`KA@m_hXmb0;#{$*J+bp6u|7D;;yMkX=Q(73W~{<8&f?9kx>)-2dG+AuSS@XWgtW~gg^v2wf3Mx!9Ui23@@ReAb_Xaw!~YWDoTkkp=so&x^028W<(;J*u!5@oyz>$OG!TkxsnjMt?!06mgPtJ$=u*p+O(`*9X0-cwb`owJuIDAu|^uy&%?4=L1WF*Q#X4mVB{Gii6{O`NKE{&v>Qa+b6fWp8M=KnERK#?zEXTp!nRy)xXe&dA?7lY?fpP8MYR0&?Zb%u8Ylc=cK`JO^tp<+bYhQ_mvanUV5Jy%;?hDTIdIcQX9Y#n_hmJYbzBOF?2GEYD=?WU^H{}LeOhJQ7m{fbZXFgbWqNp*9ey{b82loaaJ$R5X=R=l+F{NqVCFR~oU?Uk{M>{d-9(sqCWy~1m6+~Z=0y^zWUrA~m{<Q&eo`w4mBal}$<{iG>GcC&CC6-3uy$KRU*(Hzm&+MJ6#QpuL5&TxY;k6iv`;Lu*c}$qJuUFUVZrwg`7dUU+$3?74_0kVM={p!8*+~W6{kNe+X`_8C=^~k{82WNQ5yOG|5C47@Zt;}rdO?S(+aC6IkJkgN$N|g4PPiiPEbBly<HqDOd08RuDHoAyu@YX<;v=ItYT?cLTCriJl+Z^`0YfVkwnzp8~)U_Yyit`BpfvkC#u;_;2a*<PTHsX*?DBt@QJ9>EmWf1u>n3D?ulO!OHo+GfU;TkB{?G;*`e}@-R4y<WSfxZc9@v2ZG%?OF5U0;vUcWv(=7XO>h{kEGBw(#x&4<T!FQ`{P%J4ZQzQ{Xv%qRls_-b!9g&j2l|d;aEkpGX%N1HW3_mR+46|R+cn?ic4~Y09g*jrEefEa-AG>QBxvLHepH9zFHj7AS;X&DxIXa4ZUaEcU$wYOckgXmc!5Oyw|7-iUCAo1V%U?+wv+0$rMlu2<NN~*d0lbyes_N1xr7qiD+lNqQNExljh}^hHm9@72z78@Xk`9t^0L*&n>FTLG0fJ7zFUODn+kgJA|NC#NTljy87}6T>6}11mj*Smcq}GMIQoV<Nge1a${M!z4riaHioqV&^BadMf=RfCApPT-3ZvX2lgO2^)U$+_+9fW>qU3IiWN?s@b-UkB;9w;I`L8UdsO+BbzSGSHxrLm}(<+6|T%l1d$nyN-NXmf53z+MC@E;Q-;VzELYtp7Sf<H*Fi_-ko>!d$Bx_OLnwp8$(r$5ybU1lc^tg|XM%id8BQzjs|2e;rxDin1x)cg+5fQbn=Hj@cIm9cj$b>cwkewTe<j%+2aeBy&+MTgu7msWsJ2Qn*?@g;nK+vvI|Q)x&(k-1!|+hXnLqpoJCCNBDH?v84aE9~Nz0;ry3PSx*0DJpG4>ZZ(?xL(4DLB~Pa8%~*Fvm@ZW8vk80iL@Ie6P1u_!QdK8n(%w9=vZS0oWeqGrV5zvYoEe@AV;Md(iqq(@F?%!rw$7St`foGq8LE3TCvA>L7BkmW6epwO)OiU+y41<&NF*86iIdThNWhiI9gU8};&D>A8l9xpl@y7q(UA*lGSN&M4u1RQ-wKJ1?(O~O<Ff77dwLi)Z9Z`<)$q@MKaGK>|Gui^$j@KsA5Iujci#>$-fv+T=f(*jlGy({0YKcfe%!D2P8ckWN@^d)^q&jiu#c9%uSJ<V?V|;Ql^LV=(E^Y_hqu!{+BQOAH}zK_@h;Eb#XC@B-fn<z@o-r6*7V9e;tj}1im4-R3XwYJi!6yJ&bm-YAZpbUhh8XT+9Z7P^a};e;v$_q217w>pfgRMhoPv6!XLJyF$s$?0p}#~HzvDJAEm7DHYPh{!?VWQnCy^M5!V66L_B)N;s9eJKpB2`S7Ra~uckrA<1ec(dU~#IpnTCcte3ru+Zr>)Nj`<wv#KdLY?g%*<+FhS88e-H(u-~Ouq@|!sau^Uu%3*vhh+=NG_hy`t8a}xw0s(kS7LJi`(`-xoaXxk%Kqf8Aq#X{9ta9cPdLkKh?_XJ8}B>3aam@0rxCvAJAgqBNm`Ck7>}Kh5ZrnagQ{gV1#$JFguhwcEP9V5iM&JA#L5ScG0H8kR5A_tX|uo4lN4`zn@%J%@;p^ufK*P9L0x<j@caHXu&%$gv_ZG^MJkpaaMbE*Hf?4ja8%|ju4Lu)uy%9Fs;u#VW3QP#xJ*(z+#6sSZ}z?A<yJhwjEp0JN4<=)ND9C85w4jK(GU;c&0}93>GO%SQiEW4^!ug4Y8XQh2QJZWiCJN!7A;F8d=j1`o355$mYe<435rkgVPPkNwg=na3+m4$GK!De<JUV-sC_a6Y4_7`=56@r!usbCPK6KuJhi?B)eJ7!r_Uj^KY7y_{&oM4GoqYUG}ZJki^TrNrHJ#%KTe2WPU<3_{NpqxYKVC~y=+M=n?*QB1yfG`rRgY;U-;3>apZQCOeCcP3L~DRtXbv)LljjDmc<S*#5V|a7~!&*h<H0vC>I#wJ>@0NLQKGL!qDJ!FI-@V0|t1?D1mXA@C04<UWSw8Lbw4@w$rdoIU*6}Q|q=$CnUmxMAF2LOCpRYWBBb`kO(_Ul7zV-k*1^)M;oB5sZMdS;pgK5#IQs20db8}R&AJVhm;g#oD9ejGZ9r>nR%djh(P<P+&7V`gH%!JyNNkfg429xuT7*7g))L?auX>;nCO9yBhZE##LtXOLE~t!9Z%^?CtziY-sT&v!(A>m8$CbT4=Ro;bmV`~jLBPH6d4;u(2<=<DU1q#nWH<Cz0T|)1!fLdc7}rD#w|9!GZacvNaXIm-);W||7~@7H0Uw^w(J=pMYPCOU3vjhWDCJ^_N;))2s-;Hqmh?1h)W~)k|-ML_!@;Kc?40;QT|UWNI{Bi`v4+)hdyIP5KGJ}qm(!f#AqO1pl_-EKgZRBmS`J6OO2-+qRA#MUD4>Zi5j!_@I#Je6jJhHN|YaBOyp!@#s%@jAq$OC!2)2Z)wbd;_UAYAZ$!aI7Saol5rAchkJPCL_giM2M9d$R5vQ#%SV6xWCwV+W<4zT>IHNx%qJlV1i{Kwt0<*P1AnhJ>BO#}=eR7juykG41P%L>#aAI+42Pi4~mVfR5X5{*fJg&Nje{JCeG!nY28lAG8Bu*e$9btlPy<YvX+Fijv!{LAPIC(f4+zaF2Ig@y{8&H;hQNqM#xU`;b5~W_*Ha@9%HI3GWJ<eEFm6jvvz3HV{h&m}tEKugUEM>O_uj#jg9xd`=xme%Be*#V9pjq<0>(WYJ0v!+LfhO!|S<TR!Y-P(SzkKBLXPAuBjT57A22A<5<~ZGU*2M8&5mWfVV5*%yAr}LpuURA;5}6Ze12R3lL6Uv&lu?NzAux7$X`iWu4Y~5TKVk}p4y$xGeIE$)xc8uY*I9Z$2qCI}QJy*A&|JtA2M?b%hb?FmLHwZLU!07qM*KI<qj8{fa?S&ci>X!h(lZ`-b(5=cyzWe%gfiKzsTtD1Q4Z2TH;=yWuadYxH4ViD$(T~L<EjK{ojCi_fNbb`)&AS&sv@$zAr&LR)#*U*0Y4q<#Vg{NVVKh50I7Z=JQ|tR(~#P~0SW6XeH+0c+bex5VyTsu&kDe$wm{Z-60}}oAE5I-p2k&QVP}2b6z3xMfTLDdi>k4lzJptVGIN;lY1|4R-m5b(%c;H@@*^xt9L>;>F$I}s=_KjueBAenxtWEAAB#E~Kz&%=Y`-r-`2EGnWmccT$!${<J&uQksMBPr9Pzw=UL4__lpw3$zZhd9cVcj)Yg}GJshHnjm7oy_!f`J;x^O>lLLIcZ(PlM;ter6*TqcX;uUT<pIQ-AG;-)Fb&N>~uet_|5&^~(DySEs?)UeDMjl3<IDvO-a5+YR*$wqoot#Ts6D#NH6jN;K0ahAJrHAtkWP+rN*0pdtBTw%(-dp46=t>S9>s~o0NUPZ4{;`lW}Q38*0(<{|5KRhCPmgBwylL<p*Udp^yw!bIp(;|wke@<0^SsXdFf7n>RX+9f6F`RL31L%=BTt{K{x51<fjy|^RSv;KWpIi@w71pmI$1O&a>v?UZ97*0dZI5`(txr{{+yy3nom(&7#^|!UBp3pA8p>svGZ?kqrE0kQ%Itg2ql!6W5gQNE$nNVRcE8~`8Qvv{0(QPhMePJc?Rr{aM{IgUgp~`GI^htz-H6id!HAuX3rs!h9KP|bwt6ib6SbyssGSDc!NhSzgmGu0aswjvI?G&FL~J(P0FCR4>{md9L%>TLVaPX<=5gT+M!h{=;ubLb%Iq&tq}VC6ViE693J)yeHA<MQ=Tp<LrFcbd$g5Z@8djuA=46*FxAfE)yY2h;(4|{EQ$3}wu!2EwJ*6^^|3S0ckUc|WHCU1OJY;F9{3)s2AJPKEIlg$O$gP6PdR5Icuu@BjlQk1Cv7qP~%#r^|Jy(;I#q&@kOIA42HmRqp3!L;G?eLP;!fIOBL=sH9rV1%_jX&P-W2mg8Z{}PP6~iP+3Dz5#p^?0bC=8Orl;G?&93Ph?B+OxL#n~n*6(gzpQkCA_*Mrw+1em$P4KLf<uggiW!Jds7JZmW3220+yW<^-KpXe-za1+zJ)x=paRQVFAQ_<LAYl;#(m)Bav5awdS%sLQJ-z|Ct!xtc6*gZ62TvV&?t4+U4nc?d3X$;dvM-Rr20R9`$q1^dG%M^c;26Vj$hc1kwA`C*i`U22uz5WmVAMHQD|LBV=8hnkwfXoeWm-Gl1n4z-Jro8vYj3TtdZ<dSO^B%kf<$HZqEqp;6&Tz}oWg_jbU=c9m?P;8r7jA82sMo9iXcziHlVeYMj9!4icE=ZUyNN(f__Wb~;Qih)`}FUNhlQTL+m0jOAAI4`2&+7N(4Xc~PoIZ-4NixzD}PL7R17{YfNp!UYM1#INXDCEz;oveYYF_1#n;E99_@U$(}S?TY6;87wYRx*g<Xq}@TSY%7A8Bw&?9KKhv7rsD@_K{U8jxIHs6`4zfq<UK6-)PvfFwaPtip9@YECHS65&32()Uk)8oK5xBgGeqroP=S?;#ro_zohMo%_8w(78c&zxiSh0;TZb+V<MQog@$?FqYouE(;#9p-wyFw#rE9yl~$6#DiXT#q37>-{wefqQv&i<?$eRo&}w&f#*ZHB}6VV*R#2TrRy}Uc&_W&DI~VP(?Kg2;;@R9brb|${(|?aiQS}Q_sYK^Z3tWH$Tx6m!+6)cEN>-DLS|b0!>&x4yuRH=n)byb|he5qr4j5*WVt&%V|fO2COy1?GR6(Ke}-jA)uLT(oxVx?<xF!$gV~#!Ihdn7aREa;Tvt?{Q=WdsR7{q3_w*Iw9Naho-eZuN30o6PX7jzMOW?qg=4~aUaT|<bABEdFxP6vI$0$-zLE7;38UV?hQd)B9x06aFFhM+J7b*%PGWYWTJ`6+nXyixN;6Nhnq!zk;cW6d{lYhk+nFyZF)Cl`eyL}KeS-N|Gf*Rj^;@sChJU-IGt9n7v5ZGIz;=$+CmD8{=sp>$Gc7k-<!D5TyAstI_i8<%lA0iVz^1z@IMp{SjT9?v=;7|_MZ1QpQ<Oi+${$pJVjTBPbsezCnhMGCG!5c6ky)TxkD7BK<1)MOB8>OrBlNR+u>+a^@fIhd5x2p_`XQj%Iz-S6b9|AW`Ekd^kRO*A1ecN4!Xi$eiERfX$g5|9Dml)>jwQHkB@-p$8TqlYh&b`*(n3iwDC@rU8pt=5<ljfOdQn2wi!95BaU9Z#QDb?8DB^AymdD7TGU$R~d6byrp2cdle^{=s)M~BUKOoil{<vG|^9z$xNBgh_iGj5C>Yw__+CIhW;<*Z!F~b5K1Xf|gimE2^PKHZ^v}U}M2!9=fP(GFJ&0{9K^*wWAg(Llp32r_5_+zzOpZBm=U+Bpg=GIz1s|(9pflYt`(1$x$d&!L=1&L-gm>A0|QD9b!X*ljDKMm4`=8=PLs@KHMr%e3INl(axm06xmS1bngKG%JWjdRK!*4iCb)M*f^b!SVNx>S=nC6*Ht`h=z=9w*%!T*{wl8H-70H^y0)>3*Y}Dk=&_3YAc+sU?myN7Xn;GC$DxaNkp#pB!s8bLdEp^U8;p@RQ|=kChiA#D*md&1MR#vS2Yoy1<nYFkoTDPE-d<S4uWHdNi0(ytvUlYcEcp%OzfU>DQ*7MVS#|tag`(z}dQDRw?V3+{I8j0MZTh?&CmWj@u-Mz%57X&jE5ueV8o4>bGth*OF|+EJP7|I2HCeQ9M^T8Mf7(!b6?L#C~PPNkq0~JJhptj-!EkbEheB&@a(x2oz9(+JisbJ85mvZ30OOKR9Od=ISQOrZW`8_oX;DI*0am24UkB74>tD<%;V+4$HPXuJ78zth>$a_J`j`DifT<f@1t5<S8JCJxt|HOdeT;U7>TT3%p0DnD3Td5CV1M<4ymOnJw%{^wiI1^CNkgSxAnCEV&&@m6*z4h8>&zVRbm-K+BHUh}?n*9D&`z6)LSO+jAZkI@#^9E;bETEx`h9-NFOEj>onsNVcgX89w!<JTJ0uwZ;;ur%a*icBHtu+x+Xw_Qyqz>0j!2*uLsMG9cD0zUez`bMO>_N$@zm56i=Dwfx?W+FU%grRF7kcYnK5I~d%$_Y3=*0^eZMTr-EWoi%tUi5a~5k_Dr@u!zfFAK`hA`f%(geeEw-3dv~YjH?%I3m;q?y@c(+85oT6GyK_;cdXB9IKR)k>i6y;n;Dsvdri!N+GVx;zD0h8W6i!YT5<I7Q=qBbfV0*Y4|C;{7!|Bhf@xySjb`PTpguVtCbK{mB|aY~#M@{^jHJOqoK0?xMym|TX}f$SqrA^j;CXZ7iiRW%NUcnZY;mIJF{?+D_lD~)$w`Sk9(YcZ`(lXDjEdwX9&psLCK$^JxY71rPE_nlj)kx6G}@R<@|6v?`Z2uGg(j4!Ux5dU+80W1s1lgdO1vMc|2i#L6!v~3!Bx)^51KP+mY@Tsg5FO|M0nEB-)dHxZV65DKSmA%VwOP}B?eXI;bE95B5}$HE5?N4aETM86F8JCV^v^bD$5RWN;opkQ<o>Ba0<>RXEHr4uRr(5qA?PQj8B1`7T6yvWN98RMQM03>vgDrOqS%$s33%~SGl!-9Z5_HBYUeNvbPF1M3I2R=a+Kk<@QqRgBI7y2ai}D6sTgCx4^i4fMbG5bmXqZ<ZDRzb4Cl$y;F~-PM(~62*DnDXLcNsIs7UK3>OAb>L3(}q(xKf(`K=|-|oD`shBE)(wyWrL^8M4Si*rTshW_KFAdz_I2_^|EuH$LGWEBsb7KERORs)8!2=j-Sr{xU8}I|<bX<X@GC~#$aCHO=>{#Kh@OjCc*RB3oy23VTUc15qZ4h9-!pn6<PdR38+t7czT>v@SdEGV7U6DU-H(#8WtnxH*1%9(Q0H5pN{0^f!PTY-p1>j%Ti&KWd1-~{jUv}FDZ93>?|MJBZy{t2518<;t#CcnwK~DXJUk-~Z{ug{XWhU#t#<r6(Q-6tVXGUiCx$O_axcaZNzo@RGzr_APi2@J0eON;C*ZQjaANFGrT}o*2VaC&&$L-;;{iZ9&`)@`vT#y2zsf?bD4HGGxakAD|?7SL*n^0ZKD^@_5vYk6uSL_cdN}uA26$^@;jaO~OiY6kQte-=LQz8=1jrdliiYY%Tm|ZTtFjTVbH9R{O4A9NJi+BWNoJ#j99-#~`adw$1<Jr+f!-QWQ&yEMu+5Gtw^~<QtpG{F;;Kba|+x4yPVmz3KqgAF_aG4q%<*({Toj`{N+v;XZb^m!4Qew$DF0s4;y7Jxj>L1JRt#lTA5sQO&(`gCU0&Y}4>QD(9F<PyQN7#VJ#X6*YxyI>``j6%P!&*0%!)~-~^$_-cMY=_<eW$WQ7J0oruHg~`$3XYUmfPN1UkR$b7AHyV3YJk|AT((_bNl~)qUcZnAdM(pSCdm<ys1%!=J%y$g?CH}WPe1f2k^s7YdC$XMdDzZ)HEp!^6&t*`<C^Cdm^(OXNjMPjc~xMx8RDkHLaJ^Q^!VRcqA?^^qG#~s659ciQyo!aBQd>S6;h7a#*txS4154V1PMNRx?JaJMV!5HkWu_;Kw`QGH8oxNeEY;-e0}Y${81W7swzi9yUwOVZZ<U(s$%c#Bi$6{Iv(TeP{hZSs9$W;Sc<L+&pZ5+`^3z^b2r%31Y*p?|?G~`APrPbAu>)#_sZ`1J)mvnT4@6%!W5i_L7hy!yKQvON0Rj%`-2tN(~RYYty+>U%sqYUGG2zK9o`AwVm(G=!E(e7$q%a_s(Ca)qN|2+VKFomG@4f$ll5r2|SFUUqiYuj^C^f?rfVXpO)tDbD<GvVQ0QcEMsUgm)$4()GB4qgCrDoCW_;3bER%>j`zoP$JcB%s2*Q>$o~nfa(cZuoJ?gVa8k$EZ@JS->hmz;9P8gaNnZNln)}LPLoc*bF`Wro-~{b6ysWyx-I>q!veFu>fjq~{5-Dz24t-gJjCzqL&;PPgR{4U)#5mJB!@Aurn1Y}eh!S^+xnQQ$EG>~Y)Ad1}yI9^F+lp!De(&Aq&SavD1EHxRB#d9h2iM65f$Zu#khbs_LWR~_ObP~P$s43JlsjgxDl4&!Wzeb$WsH&19To76AG}p3>jrBDbRykBP_if|)YXIFa$|Bw_%re%eXeJOsT%P!K4W2Ym=EIP>znPaQ*OYGOQcgO^5ic8ZUmkyG6e3fFn{E_NcdlaTs4h-GayTKbI?sP{@5@oHZ@rA&#=pBTE!OB(2bC)PNrdJ>_XgB_Ey^e2^x2=-mSdf9FLQ~0=LYo5Zsiw%w^qFI2)(qs8^M41GyUOdJ{C`HEwV|0AY?!CUpQUb3C;Zflg}9Isglf6H@(Ht))8oH8HR(H5ypj4za6C`1%4xtT-GTba$GwZg2+C3p<VtAI$6`z{R^W_NjDXL*~q`8dPGcmJhO>rN>z{x*wO)w$Gvm!8ca}f$Vca%ct`j<Z<ONJsE=3q`a9*NrvE68I}O=`nPuarJQA?UreM|+&ZNNZV~NDLchP&Y5C~}w?QdH*673k$5y}J^+}LIpL}ORVt4cnIBt%4z{;3{P5;g)zsB{~IPNcXcq&Y=bNrpyP!y(r2hn;Qe<jJW>=ykiWBfSBA5(dm`TdwlDRO;B1#X3*f5>1MIsQ(Xm#NY72(?XJ?0lhfb5QMUf2Vg%Bn~3;xt#(z0qt5-Xs{3Y1pmagnuA{nd}tcONoQfh<b%nH0~5$uM0CR^0t>SY#Hwbk7=i&|f0<+Lp{}p8E~r;I13fbYW=?&gXwT;?KEjmT_v__qajP$`8K6y!6AbOWXjtG3_}a+opSI-5iJO7V7@lG{v=k53w2{JPB_&}iv+$!7kDMN}mU$1raOLaCUS`226;6teS<I{-XpG@l1DlzJ9;?XC`h{ZK8g+cQ)>hLg673U<I1Cx|UpZwdfzVBj+vlEaBoHvk<CL<F&}}eW?15c`?m>gemm?N2Js;flTg)=*Fq!`&vZxx;PG<i~lj5G?p2^I{7RK1NQR|ugD>cKdr$a-U{Sz>^NKQ|qHVyUFVA}YYU;&$+@T`>{t0nY;qA5r&u#!cFq{?Fb1E{WJ<aUQJTS3GBIGmlr;HH;i2(9WY#Rz>PBQx32NRlD|2!={WQ#pzdxD<DrzJ>DDe;r|T%k6IQ!@JiM6eDv?DcQA2!(X>U5)Ca#k>e2P<Lav}(LBJ!nu9kOhjF1;r=;aXYVwFLl*}^BuLK(8{p!-!><*O0hS;l4KzvyQAn~Zd3^dsH#qHLA%L|;df4^GpZn`fhV51;Cg{?t@X$7^b0)|WJgT&juN*p+RgcEZEY2<TTfd9tjSOfWb^>uTet<?@P@<vn&tFpk^a|`2vu7RZG|GagL!AcPRhwBJh`S<&F=8*69C0GGTf0oyGU@88ey37kqpkD4CTJqRI*TTKwK*$eg$B*})*KOhl4s!qZnh0DB?@-Fc?)$JdLV}4Zt?<AGV2nPjHk$w}6-!KFgXaX8@(%QW{2vkvT7BHDUR^)vIaJ=Os%t}e656DpM5DF9{1t!{<{ABd2kOwke)QK8g65rMa0BRRZENuT{J(W$=AX8HX#2am-UOI`X$+rud;hT1EUivRE#wQRvzTEe5S^m<KgUG?7B`xxK%jfmUc&z8S!&cUeqZVCm{karNN|JFuke5eeX+EnegPkoOfZA>6DZ?pL1gcX%E;k&o<^}c`0u<*FyRFp+Ivmj`el1K`tMjB8(P`R?+`Y03^4D*-)K^A)+dH{*!f>&xOo#y4BFp1#`wbjRn|OK12YSQQYG%^DgZ<u8ZfKM|A^(-`adl0A3_`#NKi10v-($nM+F|Sae?o&d`Pnnc!4ZR4BJ}6>9x}h5&oxPY-q<VH_+pCyF4|&`LB(OX4LMrD+=?X0uDr6K4`W#$970%*jX(Y9>4;Pn%|cjC_lg)myp+*mBvKHt)5PJ3$n_aug9hTxxvyV8?F!RWD&4;l@K^g(FIxUB$vRD(SH-*?BQI<1re$`H_P3olSK4AL5wly*FV60+5Uhp|MwBz3N4$|;KIkrlAA>U7EfY6Xtr$MFZ6|gaJK(hUSPQg9fIx;+ns+%kfxXrdmiK&;;tnL{%TL0%J$`YU&+7#AB{wRzgsQ?LhS-8wYJQHz{9DoF^}@{@rND5hMasGsf2=YhOa&?@Ty1r1{`sPz^stdW|ixJv=EPQpi*s*pV!M*dXTj~gM&h2W}KOYPMTi_9dOX!Xt132+V$4f_RDb-aN8@6d)>PaA<S|?-Lf%)JgpB1CkM2B``fO<BvP1r-F{WzfiM3IcnJ-r{-5p{eYAze?aB~Gg$B?gq&Ig#cYcX86d$$$&SYe4*lA+Vb<km3Re3c67IxUyxG5K6V)y|52_5tP?m}S<2mAnu@_=xR3296&-+WyM$HTmghqp;kc2tM~{YQU1ZLkuywkX0yfpe7CtdBZB=YO5!#-v|h|7WbOEO6s~moCv6EB^>vVm0St)j4YKcgx3+d@vhJ83qN~4XX^Wn=O1sLEn;+xVQF1q22}L<l+eD_ezkz-s)koWr*cQ0#m2kF_Gtq@BxQEW;yBaVEc8ajU&k0h@z}|MvpsYI6rstINm@l!{2VXz!gS4p|1U;LXv$+jKxCUAJ-5mul`*A=hf-P^ZrC7PIvSWe_e#c%TX}_7j_RbRT(8!ec$OJ@9mM~f5m{9IChD)>n~s^A3~BTs=zhNOKkAwxC^MAF&rzmp+OK5uvrCm<>C5+hYZZHu@sYrepw#ww2pIN?X0RR)A`u6#o2PV`0T$pR^#w^+1lBc9h9ZiXCO5MM10tn>{2N~FM=_g7lsR_HIK#09}D8p5f@h<=wZo}$dJ{#{SFzo?y?VYDHAEibLwvvKfVQowz$#-Z}oPqN4KnYi-4_b@Ep#cPwb<~W+I0xf*IO2$91cD5?DZBklPwmsK0>rQacsr^D!vVUS?Pnq0_ON1*t0h?baag|2PW~W}1{EndCW;O@?E)bB=WmX2g{t^ZI4A(eC0L(3;`<L+3G}b}{qu3oea-Y}Mru>f4YzP9}H=12iKZg3+=ZcdSDX(gtSFti#ZFgzI>JKkl`>7!Y&z0jES#rZ|>btU-YerqiG6yzPJb9R9d5LqF?&)y5e?W#cNteWBOi9)IXTJ7H)rU{;Mci-+MQNn9F^E~v)AWuogi|2fN`^E8ev&_Sk?h)P;81NYPrGSXSk_Y3ewz+csQvVd}3S{aCNqpFqv1yeRyz@kmm|5!c*uqtX+y0YPNVpLEjBS$hEg_JTpbZC;oMgc_?E;3Cp*vKbqu*SQUz(#=;s*zs&H40ENEW$#v%_zV)$t!n$82P+u%^m4s6jV}++?~!vp@|A#*prMR3WzgVSve4WSyFPlI8S_v)Z|m9DR<8FlcpBq#*pjfau1c8z>H!Q;aQrO%2^0mAU9fVK5cf#wf1JeZ`WZr6;$`kDcc87O@&D45)<rvTw`N2&8p3w0#z&sE-mng;tz}4)dJ4!AWn2FajSo$dB^(r_~&*Nz^}`)a!?^@r-1t}EXCRS`t#?u3>1`DEF@N6e+SYgFn#%4Ne(f(RA8aDU!XJK(4OVq)dY^iJ7^O5)&jN3*#J*J##*HneD1gV_2Mz$EmS#caOW-5gv!U8b-;#|H~{(W;Q>O#;|5q>0cq@vji#R3^?85o9QQCPEvKUyUckXz+yr=5hCWHNe$;Dgr#ARIe5JxfBPg(fG7n_fx4VG)YK3Q5bZY{SK^xsRD1}l+INhmxdEo8~NU;k;8)T&?qhI~J2r#xv;BL6CKTVTqgNiVqJcP5?#|^}$0fB{K8E;`m+11Z*E&HEnIc9mh{S$=Z#ve|Q<N`x@ARH=hjN#M^Xb^<RRu}o2bsH1}v_J4+n4(!D0W||7$9%2jO*)EcKq<3nu#?b6-d6ymug?lt^P7;{0CJqja(}yr6EcX<!ZSQ}^Mig`FxtRVO(~8&g@w-VfirmwIKXRx88YSZ<aWGS25`Gzaw(>?fP?ipFoT;YJc;abwFHv8Bz*Hmz<wUP?f=miSOWQ!P5(8dLn8tGXH<rO_;{&#C?R)16P1QMx)wv&ecrAE?)C_$?>gf4F~k!BaYr?*#6cay|Fe|F3<T{1Z3Fn<O@*Hhe2td*dbim6FDhb~9|I_xwwnL@;&C4`Xd6#ESUze3#3@7m7{F=f)gYAvnT~GyvA4Zu(a;kOz)>Yu`#VMIT__NMCnX*ae*p@?iZHLJyj$IFcR^5fg!5K?-dg}16Gddq6FJ;HEPeznP2%~n=N5<nsIufECEoYPu)((QZPw#ip-^Ls3|*Q&rzij}H?$)#dne>$5V^DwctR{C!krs^UPb^M^wVMv&l3LMSD*Cl0vgak2T5eiYeuw%kgqn&aLpIqE<AC48}`Iai9>E&9tv8Y%qMegK}KE5(MH`L%jHAR8%c3Zw$+h`?t_PiPWQvVUXGp1Yh7$<kG?QGrf~KMu8fD}{%-Z<(wrRfEytMg*>+UEzuPW1t3QI?N`zBy{m`p~6n@AO6UN6=TmfKlhU<#&HXw*{r!#utdsrLnjebfg<au-aN_u&lpbxpOs9Z~kF&c6mmvl?WI}tL&Ee|>)-Bq{lgBF*^<#bpVWYq;0P=y#f_%==|tU!fAo}hC})KgJUh`lsMO{Bf*+WxQrG?C-0y+f-4z3)`vUh;GJ6LLCNxYhC9>hpHrz0|<tImSv4U~8>(O_-6SMiEZ?FI|&Th=s(Mr21y@=VgvXPtd9-`HW>Nhb`Bm4RKuvGXpnIai9$O&AlF>*fsIkfVqh574O<ua65;uWi8CXjq55i)e_)a1`iHIsUTLJu@_MxlyNcd)^h+=iH!gi6KCuJ(2Uj8?Kfk&+?=j<zF=l7wKVPP>~mlLqHCcukTYSBkdOEGdP3HZ)hXR<jxeJSfJU0ikVjxX9AUP#KUm!0Sof6us}?^t0cfg<xXDXWw{RwH4w?`e09fE8pmqS(y0mnowI#gacvdDjvi};gDwtP=qx$ut>k9Wq$`U;KM1eb^KCksD9AFqJZrb>;__n`W>=yx0pt7lqZixGbF&v6dhZA;d=mPIp0NyLgQ$@(o_SJ0&$-BY8;Uc0$MQ5PP1ZNz^1S4m_^GM`Yoy8g08OKY1QlXp!TIQtu<P3OG;Ar^m{bw+{ZlqXm`sB2_Vv<N2pcO@)nv5Oc8FAwPsYTzh!BGX8%yQDTyfWsY+2?#ff3|(D(5KBFq<)7}dIYI$8A%-Qxe7!x2k00pT-1yGBWQ6#spT*+QEhO)#aIJ~97f}^stQ-&=wUPtpoKAs!)+Li18|vgK4cnPe46uE4*fqbkgjR<%6i!(d1|T=02lDwSJf$|K53+Ky1QG14vS&-xvYgDUE?z>#*SRUQS;ZVIc-$%ZrEp>7Y+VepKr}|iZx%R1YZ+!P#M;?p2Cro$51utbF3#%FkNj5CnfbG)92YAhAU@-^Y(8~UW+-VgxkqK*sb*ePV6#xvG_|?TqUds1&#^5rur{gF|_I=)1yN#W1?G1>eN6|{Mp5|lKzPJ)-?SeUQQ#{&_?ypI+njL^|ds$N>f%kF{BG!QSBqL%i0jaZ(q-o_mU8Ue~My+hSyJ^rNmSjLoLN-D8>+}II;(G%GtDyIZk$9o)Ljm5BO;ul`Fc+V&@MBjfJwqvdDd#$L2uU(WN0(?sber_Om*2KC6vMPt-meoX9rB&<<^H{-Y(pi0~)g{dw!VI{iJk{MqpDFK((6Myc@lMI8Y?{b8O^Glp>8-S4j}6{+yQPK~hS^e#_F*;$&qcZ4bH$=DbQDhAv)=y-6)DsjIL#?qsy539ow2Vw+d92J)3z0ooV?pOsDxifbT`d~K;XEc^1mWQpDe;iu1MrXXTs+Dc?j=BZT87)bhbQ-Ol2I{_V95-{&7H6ICP~r(Dgu&VGU!0(Ivp4(9`nvHjH#-zpUe;#)vZ^}rG&Z|+U@jMFYc?=Z;oE>PHTz@YxZc@Kv-@eX#C@9>R@=!E=u*1>p<DZY5_x3MOcfW?*bTg87=38I8v>KXSkTbehRLJ}37iR|`3V85uWfnI1Fz&<1-Sn<|G!8gOGMEhW^6|toE1V?;)+k3#qJ(jhI}?trd4F|{xeC=DJ-qtf6R$_Q$<#UdjG=i-jyQM`xo}9JX7P-Y~KIg6+X>M8Rq^AJ0(L@v)q3{jBjAh?*GR0{{=z4WTF1Qu<M^?IpzN+7XQ6T8R`F9{=TSH?BxGjFu;RP!+r3$O8Deow_@9tKh6c7dhUM75e}rn<ub2Z4nvPjgp+mRea%szRT6s7QOGh)q}N490Rka4B++Hy8p*RnCV^L--4fCa%ZNJMb>#a`^4u>5u-?Xz(Z@#w0e0^$$H%@~6kvr^xso1XfZg$Ec;poaSkYob;l?2l_{ko!=b2X|V1E?_rr;2vfE5d*n<5{JtE``djEl<I;OtN;m(17R?1*)mR?g;D5m^aa+&{23J6L3l1SE}(SX&_@4_mW?m8r~~P0bFKH@vbGsfQndg?!QQ(gJ0E0Tv%A%kt;5{-TJQXR>}Ku$a|+>rWb4Jd^duX;nU(^`|9&PU~-!Ez#;}{Y_#!F}$q5OmT~54bP=#wZjapn{Tgv+jQexJy~Hjwznx4xAWPdXU45IDAPC#g|*fkjdB-Eq*y{T3bb*q!2tusyyf1L1*UKt?MFR!rWHKUG+vOG64Ae3ZFg6?VWaQZnXCd6x6B4)={5Yfw!=}c_-|Kgx7&jD!;6or`z18L|9o8Z<Nomxyg<ByxNzO4m>Qkor=RJ&q&~l3K1PvM%^3dm-BC9?ZQwcHfy%~e){kUHl=%T#Jlb)A3q2aH-rVU9KW#4hgJ}tA-ADAYC;DZ78<JN>0!IIrm6p;3mRt+{6jEjc7~`0xP;MU{`>T8k&0_)y)VY`wl3=e>E0R)%s@Y}I^CjT<Ti+-=-%#8%%{aVi&z``Qp`T$yf5v2Pd^`?5IgZB<w^UJR5?$#T->{T@?{bQzv_aJg)_8)e4G7okwGMKpXo@Mf+IWWNwEwJ^b((B$BU9n>?!fbou(()pgpmO1=H_^RTw~(&t2m;*5ryZbT*KGb4O9#StTJQNfNqBk1#5Cl$-mrv)mHZ>zukO4u3_x#sc**52w7Ul5jm0;*_Q{66V0DCAlG}N*|Oc&G0hkp9__FwbhQ5izO>bs#|yo;ZGkfnLZ?+W9M^7!Ox$p6m`z?06!~y)mf=+37(;%>wix06fFK_Zoh0~%d*a83WAfTa%#6_EXKaQ+KpU}<_QMMTkBq$Pn305|^SDu@m4w5~6zeVw&1434jJv>kb`lPn6e=YRB^*9(aQxfKySE<n$$`^axi{P0&9G^}?L;YY*<}<T{>x5ho<n{BW^Pv057gT0)z^O5PcTEQXZST~e(w@gZBh2z3A;|Bg7}!i!Q%`cGGpITI65fON5gKD)0VWq0i^TR1$j|}gmCMN1RZ8cln<x4o5I0){yMkEbZHt7VTR0X5s|)Die01AwswGe_URAbFxIFeJUJdM=DxQ!DkiD1PGRTZpZ)u>=JE8kAm-KK%kLQwInFMeU88f8!uc$Is_;`!oz__U=8OngvM<Md-&G}{@(R~q&QO<Q#T}}y($Q62ueXOgcNk%e0Wi1Aq(e}6!29MlJd+<m0)p(m^?mk_8=x^PZ#}lKj>K3W%jLROU%r4UWv8xfcALJU;WIo+v$Geyr?X%|4{zd1(zwfD+#DES=mgV-G;^(aRZ2^z&^&Mm`$k{i`D&Yo4vx_%`oP|1{tjpcvC-glkbH7;pUVn!??5ZS(;=xP?uTeeC6K(^5D7@LTG8Oy8y|E!cd65AC;8a=aoI`*b;H4)z^|7lZ3pWrK_@^O<3IIKtJ7eJkC1+ZF}>gWDPK2Sp|A+1*3aEs{kqzJX@w`2`~SGATh)a(kjw;utOx&J$nn&UlU5lF5!YkyI!UXK+D$w5m^hBu5yPt=^yt1hf|5e-njvn}!q6t_=gs<gWR#aGtQFz9D0~>wm6e4YH__DcF3C-gwZTY8WxWw>>9{0%Ep5GxvBGSlWA9##V}eV{@r?3%z4`+t>%c!lvhn6|vh;wL0M*Fcqv4j6!mcWu(0NMzDv(iYCANCI_0sSB08*;Lu?rlG`fzOzjfK`sU+a+&zr$FW)pqCmrIe~L6b)}*UB(o)r6=$2TH>Ppr;UyYFGo_l&UR!W1fzTZ<u-{Si+TT`uN*zDX}e!|9~5;tHk?F%G~QTBG^IU))mljB=-Af`WG09Zb_RMTWl6=bGvMJ0wCifjSvm+>jpu`A?FY`jjpc)8z=MoQW49FGL~OO#>*-|j#20x?<vZs601QcpDSMgs3we#({RSp84?an-{PL64%){krL>kV_mB)C{*6?ngbV!`=RgBYFm+*cru#`zX9<a>>E^4e1(?x7ELGz{&HgSh}=v6Z=chMuq&w&T^fy6CnoB2bD(Qi34#&P%42|Q(39l2+TGf+X|X(CrX2elB`n?Kp$9K^D)>Xyua&RJAit#1Z)DH(G#y*Znc#rAHYnRd-877-Wd%)^jjw|ndYo%ah7OYJqdnMX{X6yq1@%<HGb8#8u+&ijS3DC`Yka||;pW2&}4=j^HzNm<Pd_^J|_)nw+JIT6+<ezKQYXSp$9WyDx!z>6q}-A|cMd$PDUY#br2W#%trG473~&Y6IpsN$@0K4=2)3uvsOPnwX0vnKU9Y65;Dms#z2)&!u7f(zHfCIDVBJZj5&+JtNlYjU^aCIFl#I2ki?-UOh=Os38UPKd3iQrYdLgujGb=i1j)(u8to0+As#PM$D<(5cZEFffonT-D%d4NtZa2nf8;gffdjXkOIze(koi^ida+F7c7?b{M16Tz<mSMq<?v);IepQc;k;(d-|QsVx5TAIYT>R<ob|3mM1hyQdFezA+i19Alrt{2dzfDwr0lTT<YyKv&8db<Q{@@p49(>nwa0;p1Y=ie~))sHt+R1<gWN^^`+43l<ttC1p9YejskBtb6-wy6wQ<m(1{F<PnpZ0j|>8<$!(%osWI+0g-JeBSWS+0+A~tzdn6XdPA#p)GalSNB<>PvGq{&2INT|yB&qz&>4>=$g;Ye9t<1T4KW$OqlIlm<42HXsag09=u=Zh=hI4PUj7Z?j?Tf3<V1R8251#C(g0_`r>e9IAiXGncJb=XqT_M7u#yL1OI#;}#mxSVN){DmHM4&tHZ(W}wln`1j8wyu1<i(zGCU?}%#LRNNXb+>PS5@y+i%c4+f4&_zdcNgs1Hs_kxoGBCO}O>`E9kn`uk$%4k;NPM%5#ccZ@Z)zjH^+g`DVxs}|rDzxw-X({kayEj=(BOh)RjaHTuJkFWHQOmEzp<9^RReIDkoJ)&2`+3W1z?V>*U6dFuvaL36TtmgTI1JuW_M|esYs^_tJQ8CdY@GFc|_OcYtr&gwbzV)!!E!L0l2Uq`qTG)E&{=}-3+;;W<yoDL+^<szI%$Qnj6yZTK|NW<bF7$|@x0^ey3(?MxeeonA;2ZE5Dycv37B|m@t?JAoY|%Z2cNQ+U&G`tzY%<JT?8sw3UA;XlVdB_s`v4@t!?LeoWmh_i@q`Ex&Mu9^YjmoeJ8h@n?DF(gq`c6qBC1N_&xiygRh@G&-A&&ofVyiZ$93upS=tr53OuZ}`?7}_M0@9ZqjHNN-5ITo5?Vs$1B`%l9YIjZvJA&o#2MVofF@p6-Qf1~a~}<KFKR~&fT_WsLk%IE4(VdAC%n;aei9Xiu#OAa{JpI$ytoXR>d7le3bVm^r+#tk+%i9gORZHXEaHBtfY?9<0a_$gV`+)AK{IL}3|TP`=-lA84~!u<=JdHklUH;u$K;9IgT*>`>{U!4r^Z&J&}U?+6kbttixi|j%w9TQbSlCn{!cK=4n~t}NAaYu<IC$y(E0yycWhfFH0!$+==F?&YdkTqTJ0Z}>r2zph3sjDMC98pE9@`expn{89<EH~7ydf2TRp=~9T@T4e%{05)Mw8y=MA%e2Y7D#S*1o!p=~O=8c@`_Q#SBdB;%>iue35R{@ja7`us|-f8N($RXF)<gyvoR`~jS%dr#oH#1qc0!QkK~gS<tXzIZxfqSwrRB5*k&j`aK8YJKi!N9G($`U@E}5<ThJeF50p)=AvEA2u)!S=eH$lNgcuyx;B~4*qqkBEzy9tt|M-Q_#Z0dWhoRp0uBP;$3zJ1Q$-mQQQ29Bcd!gvmkb<82^RxC@(FrPoo+C*2-_YK7Nc(bQ~D8H)Hz+Je|Fq=;snLjt0_J*Gm`<|F?_6Rd;&6Lt2w8v-;zeF&Ufe3FlM`bW@EsnO}pec++cs7gTRKOi~!{p+DXtPnc}=PB9n6^)^hY+b}6{fa>m6#pEp}aT}^lf{Rl-SrxqY(s78XVV<&L`Q)vAeL6L}W6!q-3G2j83kWz&TrKcGmuW0cVoAfJqMT7~wC)ZaNIck(ASO9HtioRlwLmHwi7PBxtz|UN6%;cTea-FB2UEyt`~_?-3<=B*r~GePt^HP9cZg+w16jgia)z^*Zr9CYSsNSv{<uEp<9dgPy+H%}NE0A<OvxYwlemgQ*b+GTf-t7EPDRN0gv#Dqp0aE*RD7XZe9aU1l^|XslbBwGM@&S5sLTpnSRNY}Eew+!+bk^2F*+bxP?pVc5&CJ5hsi{4NQ#ae1~nGv?5rBBLThR2%yw@UEwlEJ%LMaP+X4Zg1Yi|8rge1t<d2g__=;$Y#QGA`!q~_A2YfjSBL*<hB7ra3$&6b<1rrUPG-?8!?Yvzs@=kRtKXF#YOpLtGzB_P=*ZMlgoboW(_^X`-%NehxKJuq0j)(_Ni%N|g&c|I}B2-#N&m?tB{=JAS^D{G??i~dH*VA%8q*XFRD7U-a5u2#xF(8=4pI`g?@XeT?4Crpz2S4LE4^OKY`~C<pC2_k?7s#tlzjY)}ZPzfVC7x_Ih6W+-8aYFREJ}lCJ5NBii7K;Eo?frOKL0p4mQ6(YWjj2i!(8C8YN7`|a4=IEe;}IZ@e44-N6^1;vcLd*SxSeu+etl#Y*4~;2l(~?4uBU`EJq6{-R}Sg;!BTbK-^s!$72OLAKl^;Qxoh9iB(L&C!2?t@?zlm&%kTSxU@g;FqWk-Q-k(AcxHb{&@*S&#|~H}!^(Z5Pd@4ZN$Nn0a1wOv`GbJts;;SB2m)3dmz>^%j?axg%ir&||I!kBYigE+am&IWm=UhVi{2;M3+z+7B3Dz7aWuxU604sZ)pcQ$5g%Wk-Hh@YJE<3@->Lb16f-4`A<%+Cpgpe71R~@*x!v5$5(oNSirWe*iDecg7EkYz=c7>e(Tp+2t);kRRV{Yk%(4cjE}aO^rM}P!daD~pj_tsy!2)RcOmO!uN5V=*EHX7zHEdYa12?fTvcQ5B6Gvl|$F@xS_#4g%V*!cwjEKiWZ98gYOgwuiv^1t{4Fm?Kit%&;G)eG={H7UCoi&cd5X>G!@ET7Fo>I&+gKi_litrbG8o&a{fbA_jGYI!WI}Th7y%8}s0lqrN6P4WWSTbrzn<fdm3muTlf|?V{EpaX{8!`)O2f#w2CxCM@!3iTNIQk+$NBg)xm@ZOA)g&UEGZ;sqs%%MtU0{&%+g$|qAp^SIADmCQs1OORFZb$9WAfQ_*(IG+)NGTNW&*Xcj7H6>GV=mcwo$*y<OH8C&*!tUyq3?11`Slj6xvg9*9Q^U_F@XL$FTE26iFhd5OD;G^g_y4)=L)D1_D5pJz7YHN^(DIE#FJc!6Vj|Sz&EI@ntp)0<jE7O&z7>JiKYlpQ2S&n_^63@R!A{7C0_}2KKo>AKPh}qQpbG)Mj<R=&@LG>mL^e(;WRVl=-ZGY?K|mez}sERcQXQJ-QK?CD8uyWqjE5d&ecF!Sm!spLZYi;#GI>u9#_3Hj|i74wWZpluSSV^chlEZ-)e5Hwd%4k^dZ~tkf$zW+kUFC$eDHRdRzmfDothrdGr>ZKl^anJTqH=FFHsY`mVS?5Gtq&eLho%lrYa*ON+I^~dX+AS2o#p%WqThO|C+Ru&nBcz#Q+rXFFw{0QVIaj~!ml2uHAUeeZ%kdOjX1myW6a^1`(p%!^^zMUcKCeF#{?yS?*h+z0bJqdYcoSq0+J$J@xmlb~HZLGM`ZbILeX<2ZnS_DpYZ1?yDZZf+*J}h^yT;UTUk&wh#@yQRJj0iwAkmG>}(8jmay=$k<9_smOqM<!DuhYqQ2d>@&OpNNMwya>#_Q~AA*z4GS&|_gb1lGXV={1D>+aE7oeGpN`BR6{&@lC$qk<>^Or6f#7W?1UFPDmJ<2v(17(g22{0I5cbDVR}K5hHR_c_wQwKq^vKRl&Rfsc$I}xO)r(j&SG_gNQR&p=u&8K&lF)l9+h`QqfGpRWS`X79dfH)54hif)U5lnh}|dZTK{%*>OUxP?bENMmy&a-QRMdqS^<KVkBi{VtL6^ojZ(Xh;rL=j|-AoZ{#G;r!R_0HC!uXQ`g)d(webo5;h&ajZcJ*?8)n<kkg3c$|Xb?E*b9dfVT_7jM^MX*-tpWvJ>o*blMQlVaAEs_5EBHaC|Yjs`y`pU5$Q_C(zT78V{?Kar1m=RT+_M8yh!dcewMSm;{~Z%(io=viv#mpz%I=R=gCeujAz7ne*(IGm97=r4~Z3YiiD&Fqnns7ngPJ24btC#JEoD%Xb9c0dt@$T2k)0Z~(A8L1a|8FzI#ZjlD{Y#?aw~RdFu8AXAbU%@S36K}w^udW8OMbT^FAk)1YRm?*=;Kb?V7!eOa7PGLI(o0~E4TqIZS%xtQd4c(cwJ6cRc`6*;F-O;FbQyY2aZVI=<7E;TEZs;-yI57lz1{Yb5wfUTZDQkk6OEvCP>l)ypz3km_vsevz^a;TkG}18y9<@H9nAiF!BhRz6u?imGw$4|Kc;nJYmC<;)egBMv6NSf#{c9@xKB%FU)MuRtT=b*xs4oW8%4#1x%Kq{ibM6Otc>f~eb$~m{Jm4s6fnKB93r-R*10OdOLxFm^Fcd-h;E~5+oOt0;FSp9EM6)qt)A>0i$61ak9P(Bw@vMX?9O}6;(G*lC8z(#2RD);HkD-`PG?IWUu!!Cm3hn%<5;FvgOGCB$ONy}4#RvrTelmu2zD6LZS0e?-6SGz@2i*U=!iU@_2x)8??w%b5A-|w1o7hzF9@bmnI=4~rOJ~43O8o$7hXgBdkbu;UUnW=umjvV_$xLC<8?8`!RW3FgJ*C`+%u>2jy=0Wtlc{w`)zdaBs4%0(ns&p7bcRY2LrY|_zni8^l2Kq(GUW`%$)hTbjcL6$xR^YJn}!AHswb4DL{k+-2rx@1t$?!1LV!6XLLg;Y1_6^QJ$Wj^M9|62sIxi{n%<5I=g~Z%sSQbtOM9ROWyy7tThgT1qJ6;0P05m^3<jsR1+?4Iw&?8smHN{17Xb6~<3&YgI(J|&J&hqDE{NuhhY@*+IY2Im=9OpUMI$_Oz^9d+dR;JmAPL1ziLUWdMxibEq^w+O3_gA8HM<&bai{zqAl*nWK+5k)B`(pBfRx|ED}w^iZ^G(xEbPz8aD%`Uiv8iDsH|ud%8drSre{D&s@ef1B6hbCiE=?9vOP5(8aB1NL=Hvb4}J=T$c!n*=c6#GoKWoP&Mc3npC~A8m8IMch%+w~o=~{b-D{e3#>hlWVo*V06yc_)F%0S`i;Nzi5DZ{HRTKuJLT#heKaN3|pTM)!#@~zG_##ym^m`%F)^(E3#>fluy-<{+Ji?d2=zfqa#Y&JbhLeZ4OzNQKMn*FDSb{@U4`{ODsOmhhC6g4M%JIyFk9QCV=!T{*&`?_6+<@z|0~h8}R=)<#zqW|~(k2!dSC!%DEcb^MEOz_l3YK~G^K$dAmF8J)Z`b+{J>eUf#zQW^^?LER-1%Y^5$?=5@d`GZ709<P4qI<PnEi^|rI)+!3n1Z~AANhf_k~PjT$yhfM~|Ia!E(Rs_slv!wV3=4CXZX};HNA}Ty^wJw{tl74EqlMbzEts%29p4gesOqrXX)W-S1iWtBstvMZu8L-;y#`1C0zPq`~!)<7<Cf3z1q=8slD2Qv4+&ZY{Vi8Xxf&3NMQc{bxe_g~DsH+NY96*;-W>oNgB;gRY_)sTK|kQ|8+=8cGf2Z$d1F+Nrp~lD<^cjKY&S&M>&h?vQ14L*c_gc87vYqBQfA-62;QV`<Iq^*(LnXo}aKu1UGkTIME+V_#>);%xE|o&wFN$UVj(&%lg=mYRvEnm7Tc7izc9obz(xcn*bx0u7(KJc2O`6@}?b<iuH)XQd3%aH4>Vya>~9qJU#o$L@42^7$FA^tL-|ha4m-2RC&#)CHRfDP=Q|Lz}zGq8z_}C|Va4ZN)`Y1p!kDhdL>mAYigGEpU0u?YN@$q0V{ck4kL<2RfoZDzyVF!@6_tdg&-`U5>zVJiR}RtsQw;jg?z^f7nJC)1N|JMpM5i?fIEJ3;IP!2u?ktur_Cu1+Ep2R~7meC8*jX_rtR*?iMU5eDF-$98_o$+_FjGCB%fESS7Wm>^HT<G{+swPD<irZPj;`RAgK-UbxL4U}UbRY;eSG!=f1L+(=2;<|0tshd9ML7WCKwBAbwBjo+Mwgiz(K3cn#@_Kz(uGwz|aPbcw2rb-V$ntsP)#ykLNCSGIY1sv3vEZs5%W+yp-{bZ4LN-N=qR@#K35@CeR(E56~8-J{UVdSZ_{_#)t(O+p}`|Hv^_A<uX@Zq@GbVDeYmTJ-n=d!|a)Hn`pf>ndPn^2sr!U26KPM%<jVd(xa6(pI@Gr}Xto6K9@p9IYeogF>&XTN+jM~jdVMxk(p`Dgugoh7tvtRQBew2g`4LuQw+_SeXrnN-4At1PGLU@>+dZD3?QEKZfZlx3(ExhsHjW0?bFtl88X5=N<(G8_+1G1Vz^Dl<dB1`Wo3BCEO%B~C<R8MJ*eqMsMXKBDbPfrf+BGG*HzFpCT^@Z+52F;SVmTQF9s_~d-7U{KZIyzWI;AQ+KnczRi11|S#|W*){=Kl?apVcAeaA=w>NS=BI&Z2ryS{^7XaU)6ii;ev{VJ}LTn0!|NjDj8nsNyQNPiW5vydUOlEwB4Z-k~;|GL3B^9m#f9?avuy>a4c#}0md;gXgN!hD1@*aljGP#I&oiKc&_s=Oh_YF#E<;CyanN^&GMy>z&=#B8p<SsfJIafrN2Mz+aZLlp#7%@P)vDP!5_m^!mTGdH)Lp0O5n|6{as7ZkHwItV!3hjRJ9pGqSU9UXERI!8|ul8!FuXDXcKZV+&YymudoClR#f+pw8|A8mZKRe|Af~JJAXLp?+l0)Xk?os1p@jvauXLq+xwQJ@_wOdFRNQ`RFKQ9P1Hg&m2~6Eq5X&LZneMj#RY9-Ecm|I9Uq}bWbxnjSN~kBw?}`TN`afX^-AAtH-L1t(x$nCxA5o-Dsw)d6MfvRz%K9fwtn0#HXwq(?h8V=GFCEN-tOi!YtXmr^>N?7yIc{I2$$!Mn-k(kpepUWSvr-(2KBT;I7b%#c#%Or)r2=VG>WbF-jx*|6bh_vVD^92Ljqv#^~Rqx)pYZKd%^I!d(uNoAA{3)58sYKrf{`%o)$w_O&#@S2G~t4Bo+>Rcvv1*@Z?{%klEP-!7apgs<_5p+SRYe^`SkG^ftWNJ}mv;H?NiX?VRo%Z9_{qn!GoY3H&`4J8&9SnvMpC`r-gr(Y-IEU^wd5%LIcu=r#ekdi3YBxCeI<6xwzH+&)<w8WT%6hpxbj0H$aE;&9#62FE&Ymb-0t5^ay4^&EBG>EivW3NCO4a`_#GLBHMHX%p2_ZE$Joi5yLPFnNwruWEdSd}#m0Q1rpEpJN*BDEiHA3w3#YTJOIscbZ`6`zs2|#=irDfH3Cz$98vn-=2%!Tb?tsGP}?`)%IfjxI21V2FMno&kb(T_QUuc0O6Uv7nn6T#QasS?h%COH{ZO^tQrrw{j}LZ3I;@3!3%?Q(f+~PD~Yj>TYv|$xQB0c1MUML`V&Z@{)0P&mzzHqs~Lc@#3Y3J^J;$#1uKlH1%E$6AJZy$Z6d-=Db-^2ZTsyw<7u-3pY_f0n_gn@1B*PuL+#+*u0p|*M&ZGy8~8VaUj@U3!Z(YXJIH7R?_4eMM6-9tKaab|;Ek(bq8I+u4%=g^9$x~T{Hj>OIr!Tb_`f&bwwwM?hC#C*4yd5{y$Qn2tgvO?l#YC4I}nqRaAPCeaq5iKZd_zLPE%vSQWvgVO7fa;7RiCqM^0rdG0DY&cu1}?N|`H<o_H5cp1HE<b9*`<!sF1a9C|xc5zE+{RZ2D#DXdTJMt!1Cs{|`*I1zP8b>tG4X`Gmkq=s{(CdV$Fxo~|6_>Sg3?Qs@3i9gy6lG<%g2|Rvld;EI0fzfHbsW?R8IK%H0<#db(80lk@csli^Wbl6bqvy*d5v4nX$2aur1b#?OQF|y4QZJm>_}o9$Ob1MK`<I9_-@zF<$#7|YWUiqHT9V<Gb6wkV-sQ?@x-)rZjwff_BwlnidZa>$tNiDR%~69HI{GA7Ts2d4Me4JN>rA=Pv?TeWL`lm^_KEDo5zg!A`Owm;a%iU??DUvHVdj%nhle)qw7}jf(Mm#!D#b|?sH(x}sSiRLgS<M)kFySl&h8BAgs(Vt0oHMnJ5MX8t&qh+kfSLa6s~G~<xSCCiLtRIPSHMj`RDt`<H<lHvls{K-9jFCd5uSkoF4I1L&g_muQY9CN~A`oKgJx~maec$Vg~52<oWxmwHbrJ<djcK8BWYx46r+L-fq4h*N_8Wd^YM5PPw`?vk%L~!^qs(J!y@5Tb$WFByv*;dkf@XG#SFaA|@M3y018PIE9U29hR7gKGz^<i$)FL>GbT#XU=25^HdFd)m|OiQbo7vr)P>k_l&bxGWF~;&SFFI{%HW};MLfP&}E$CobKIL$A&h_q9h;%FPS|Kv5w^^Iqub*2qOd~I-fd55d;t@>ozW(!S>=l$bs|8$VzZZm=M!joMOWf8m{Dp>lf{CRW|8_0N9B|>Wx@Lc<TAQ6DLY>NB5j7XM~+EFxA&5V>I$+>MC+fDblaG$qc3H$+V&aR+Kx+9MD*x{56_ndpFh6O#(KIxqO-Q(jY;WyS~kYB;~>U9`3HnK|0%Mle({s+_OAaR?p*qLUHyL>>=UNjHGQ6qj*G|2lN-5msM&V`0YFIJI?ATV8E<(0C2^zj`FYD?PlE;MVs~Uu<8wcaxK=x9Fw;0VbJ7CZzF`0-XcIUGWEpw7a5#J^NhMEwXdM&%!bM{I|t!is}bx?m#AVxPjPj75iPo2d|LoLiY_s|H7iz_F!9^{3SjoYF}pc<MjOUO{s|~2_nO6{vlE(qf@cNcmed-a0fMS^e@X_6N8#Q8UFqPC!;3PWSQc1y-%TNr;#!U(T^|;(YYTUzs=;Fudq}`%_}XiWBB4}`Te_a0^fBm;lNLBuyx>&JKMZb@!<OUN{(^;*1T;>D)lP|fk?I^_0#^a-Nj+NlEa6cR7^}wQ#9rKs67Hi%lA3khO$c<Kr5verAor!8kcf;DVu(m?Xu98fkD7?HqHxT2(e21eU`c$__JX7qa+OXGGoNVZv_5fU>a?yx<X++O&wU&eY7lN?a98{8NjodUrvtW3%i8MeY(||O3!<pac|?#!w|86)wM~oKXXrB##%4__Cr^^mA+_`?#k=<FLNmr)c__o9IAf--y;v{8;S|S;2_2blySu+k+U)rZR7Q1x4$3Z>6}@#KykV8`wT&#g^(ef73n}coadI%cfs+&;Vk5wvzu}D>)p%ys5cwOb@jJo-eJZ!YUc3=+Xi%drtkCW4>JOXa+TO2^V7E6{)#CzMXIe(7H)JXC;esHmBOJ>u?%v;kW2}~o*Q(n9{2>c0{)r&fAO7D$mX*^F|L(Ylzx)d4qBpKc4FRz}?r*o6_vektxgna_$Nae6eDPmqkrvaCZx#n|XAb@^UM5&u#W2zpz<ymXPB?z=U&R*W2S^}73-y;T{-0H4%+TxOHjq5<-vpir<dwi_ty^kdwKC~YTLlO2W<Tx&n?Z9^VIs~Msw*0ML1h^x17DJ{<#7k?i2ndhgUkHx9`S@|rsT3raCTz@q-yObHSnHyZcF0|XPM4hdNsk#Q9s#VKn}{|SbG>q<C?xd<ebn+wJ6KgGoQOvW+beh>)cHuT!?>$bC*~3^PamvQDJ|@xeG5ndG2#JFD>_2;JGV{>iN&zTp2v(XFGRgnyA0x+?5PZs(*%aH!?c$hk_l)(Hse*_${oOF8;N^rxE4;$Qi@lty_+RrR2~#Rp4vmyuNw3FntR5(XF>VmSRk?N^30ITEOe`_-mfy;ox2HJIKvBklU)-n9aF?BNv|KM*tX0Gee`{9;%sLHyM@(5;Rz92&MK@5dET4pGaYEKd<p=(?-!FJ#@e7gNJHvGjDC#SX$_op6J8RxlWCWpq2^xsPFHCP8WUC`a7G0-<nI=7`kMO^$!TqwN${p_F9k%lPAL}iLl$@$i6g{5|Y?^NQjYkl34nG!i%C7QpqVjQfXoDfM(v1z0*rj5ozRHut{FynbdEl;Fz889jEwnpCGfa#G)IcumIR}mfVICrTF}#BvOXnscFutmepTI7%UCe4emq`78{5prdyA6L2%1vGi68|{BiZft^a+gQ?b4Dr1ktuc@(*~AK2}vmL;FmF!>EAZ*3EGk2P!mz6xc0r9*`nU3pr<9fyc+PL0PBzTOcTybnuI*lW*ybe34ScmfNoJjwKVLkX4-J3*l8eQxd_Wm9k}{w$5jxX%;S<^?VZpHy~!1!7}sgoxscr23rR4l6`yg})q8{@7KHlMhbaTa4NeDez?g6F#;-^nE!|x3PaoERN=$$XUUk;Y0?ahZ?mW{Uxs-Pm1#T4Bh_ldkrc#`rSt6%esHw=IdYzkE@#gyqWczj1}&uvVPtKR8(d}t;?bB1emby^Pe4hIr0b>9EnQ2LpI1zrRV@#uMrfo{A?sPW@qb`ugA_&d(mEa53Zi*P&~$v1|CCJAZ@hs1TL~7nF5B;60Z2|?$HxdL<GBGB5Wrq{&gYaps<}pu8O>JN-(ChMKv)d(Lc`(mhv=zwy-o~RrY+RzhW6NJN-0#uA>D9+<`GCU8}i2Q6^bJ>F~|{4b@<+WsG+&+7}@D^0G%}<wQp&ju^%<8z5z`-9edg8IOa$zXM&F?Y%o}Ug6OMmNY&|p@IrSVFnd=nPW6BW*a`0<1z2oM<9v5f`7bOX&<f+zS1$CS|c%g+gvMAH<5F%U}{|@$cGy`Qs1}71F%GO=|~?b{t7=l$0nrUt6JQGw*+@8{F^t203k6DpD%F>%mQ4lR@86-*UNI@t<NP3oJja*E4jD7^M76$;mYI4X)+_qmZF^I&2=|lclN*R4YIZmk|_%oko=Vt*NU;krmL^4t&Oq7tt!)+*Y=^0sld(x&JXpzkC#1R4npU<j$;3Qv(idQk1{ONTEIv7>dm6HlJVvZaAtF2B2k>tt-294#KTC>jVmZnBjnSn$erDEP9DxBZ=&Z_upe~R#*Jl$`MBMXGVaEhZTG5BL?EXupBBG<p?>IBJ`x%TvMr|O*+irEM_^}Z^{8gib224CPAsb;o&0i6mWAA&>L+`bCXSh16`!GOW!KRbO5(&Ts0^Rm8CqdQ@6rUX*%aUhm}8(D8@vfF43ozDn1$X3Z+2IMdkxVdkB7T;KOyT{y;iK8!c^ZEyPH+OlS4&ZO@ZP$(QbHYjtf&Q6L`?{#q8?i5%#@1&h((y%MMZ|SXFJZLzn`JqOx$(cZsdepkPT*n?5y&BH>Bk3=XQ^oT)gl@qvPd(uoKn3s90bg0rw&ffNwIjSHtM>~z|`-L&E)mpAy*aavL>uq??0>d^nO!-7Fb8g{hj-VO}HG@J$=cAD5x(-Kz^#!)YC&Utgqu8E;<Ka3jejwMV0EGHoi({jZuR3p4wckGbR=3bHVG-iA~)|4HMOr)7mkr+wVCZZS_K;!)Pg~a{qNRx~F;{=!Ba3MT;Z5_?2l4SZ6nf3rVS=VaJc?l#YHBN)YcxJ+Q@@Le;rl2Lq^5PiU8uU>+Q5e%j@CFZO`!QOrrQ|lqu>p>B=Cvr2f|Q-0+w@f)IXAF7tf~}KI&tF(;hfGeM@jXp!UUpeif0lg$i{{&TP%e;s3!2(%TnkK6j4qq4$&$YFugc&H57VLvcLh|e0`F<;Hi(0oC6t9;8NL?p*Waa9WyUOVf2S)NDPsNLa!1+lJpsbZ1Pl8&nRS*8#OS(P-sIIRgrlZio+6(;j-ZeN?l``@^~UokXf@lZz>umAsdjJ1iwmR$}Pzi$ptmXn7RiC;jhA}&&fiN17BAt78V0j0*^2ZLxlyw6mpa`O=uKMVT&?KgTi16m@yv6nWvD;nlX=0n;^@^JQYsbVs`0Vm9X0D@E3OSEw2kdU(&9_4@16kZ$Hu?b!KVl>_gg>*g(6q@sa_szd{+O<DG55?mj>aTW{_(kxBo=-u=)KafRz$=VBq8W>87ob$IX(x5t|v$>|ldS0$5pro^}~RLZ@4dE-6gSn2(Gy@kx{Omd@2aol?Xok3{?!{Zc}&bL4`9OQy!2gdjubALl{+)4QNc0W3HzONGzXE<Z^_Wtv6d38xJKRM~vn_4PE3*`rOCJYiiStJ8PbU}Q8b#0354j6?r0kE#p+Df&ZTUkt4)r9zk!>WB_i3v}GYT?qne^_kLDyiaE&U3r>fXCCNL;+qIig36Ej8j7FWmZqOfKh*)7=6OjB}+%BO4RW)2Uxiwvpagk(}v4<oIjtsr4Ui<bK^QFhd10u(%nIuGLM`-BwAoG=SC+mVJ7rDEm@IznMvjVS<!;Bw9sXe;%OH1gf4;77C*0mq-rd(p2L?*?_12{#KlbLrAf(zkC`}pWo4CnnTf+!Q6!CnnUIa8c~L%}u5ZGk>UqsX#7XwNr%B?L)}yzsDX|A}@?~IrnLCy6fB(P#51%6W`~'

# Modern Dark Slate Palette (WCAG AA contrast-checked)
COLORS = {
    "bg": "#0f141c",
    "surface": "#161d28",
    "card": "#1c2533",
    "card_alt": "#222d3d",
    "row_alt": "#151d29",
    "border": "#3b4f6b",
    "input": "#0c121b",
    "input_readonly": "#182130",
    "text": "#f1f5f9",
    "text_readonly": "#94a3b8",
    "muted": "#a3b3c9",
    "accent": "#2563eb",
    "accent_hover": "#1d4ed8",
    "badge_fg": "#93c5fd",
    "success": "#059669",
    "success_hover": "#047857",
    "warning": "#f59e0b",
    "danger": "#dc2626",
    "danger_hover": "#b91c1c",
    "selection": "#264370",
}

RARITY_COLORS: dict[int, str] = {
    0: "#e2e8f0",  # Common
    1: "#facc15",  # Uncommon
    2: "#60a5fa",  # Rare
    3: "#c084fc",  # Exotic
    4: "#4ade80",  # Divine
    5: "#fb923c",  # Ethereal
}

RARITY_LABELS = [
    "0 - Common",
    "1 - Uncommon",
    "2 - Rare",
    "3 - Exotic",
    "4 - Divine",
    "5 - Ethereal",
]

GRADE_SCALE = [
    "D-", "D", "D+",
    "C-", "C", "C+",
    "B-", "B", "B+",
    "A-", "A", "A+",
    "AA-", "AA", "AA+", "AAA",
]


def format_effect_preview(effect_info: dict[str, str] | None, mag_str: str) -> str:
    """Decode a raw effect magnitude into a human-friendly preview string."""
    if not effect_info:
        return ""
    cap = str(effect_info.get("CAP", "")).strip()
    if cap in ("(Passive)", "(Set Bonus)"):
        return cap
    raw = mag_str.strip()
    if not raw:
        return f"cap {cap}" if cap else ""
    try:
        mag = int(raw)
    except ValueError:
        return "invalid"

    # Letter grade scaling (0=D- .. 6=B- .. 11=A+ .. 14=AA+)
    if cap in GRADE_SCALE:
        grade = GRADE_SCALE[mag] if 0 <= mag < len(GRADE_SCALE) else f"#{mag}"
        return f"{grade} (cap {cap})"

    # Tenths scaling (% or decimal caps like 15.5 / 2.0)
    if "%" in cap or "." in cap:
        sign = "-" if cap.startswith("-") else "+"
        val = mag / 10.0
        suffix = "%" if "%" in cap else ""
        return f"{sign}{val:.1f}{suffix} (cap {cap})"

    # Flat integer scaling (1:1) — note high-cap Imbue IDs (e.g. Cap 50/100) do not map 1:1
    if cap.lstrip("+-").isdigit():
        eff_name = str(effect_info.get("Effect", ""))
        if eff_name.startswith("Imbue ") and int(cap.lstrip("+-")) >= 30:
            return f"raw {mag} (cap {cap})"
        sign = "-" if cap.startswith("-") else "+"
        return f"{sign}{mag} (cap {cap})"

    return f"val {mag} (cap {cap})" if cap else str(mag)


EFFECT_EXCLUDE_RULES: dict[str, tuple[str, ...]] = {
    "Weapons": (
        "defense", "toughness", "vs. ", "damage taken", "attunement cost",
        "yokai shift", "yokai ability", "running speed", "dash ki", "dodge ki",
        "tenacity", "faster winded", "auto-life recovery", "extended invulnerability",
        "extended dodge", "untouched onmyo", "untouched ninjutsu", "ninjutsu power",
        "onmyo magic power", "elixir efficacy", "sensor", "resistance",
        "set bonus requirements", "amrita absorption", "bare-handed",
        "bow ", "rifle ", "cannon ", "ammo", "bullseye", "piercing projectiles",
        "auto-target", "sloth (", "untouched clay bell",
    ),
    "Armor": (
        "imbue ", "break", "block", "parry", "quick attack", "strong attack",
        "high attack", "mid attack", "low attack", "grapple", "final blow",
        "melee ", "ki pulse", "timely guard", "zero-ki", "ranged", "bow ",
        "rifle ", "cannon ", "bullseye", "ammo", "piercing projectiles",
        "auto-target", "attunement cost", "yokai shift", "yokai ability",
        "sentience charge", "sloth (", "untouched clay bell", "set bonus requirements",
    ),
    "Accessories": (
        "imbue ", "break", "block", "parry", "quick attack", "strong attack",
        "high attack", "mid attack", "low attack", "grapple", "final blow",
        "melee ", "ki pulse", "timely guard", "toughness",
        "attunement cost", "yokai shift", "yokai ability", "sentience charge",
    ),
    "Soul Cores": (
        "imbue ", "break", "block", "parry", "quick attack", "strong attack",
        "high attack", "mid attack", "low attack", "grapple", "final blow",
        "ki pulse", "timely guard", "toughness", "running speed", "dash ki",
        "dodge ki", "extended dodge", "extended invulnerability",
        "set bonus requirements", "untouched clay bell",
    ),
}


def filter_effects_for_scope(effects: list[str], scope: str) -> list[str]:
    """Filter formatted effect dropdown strings for a gear scope ('Weapons', 'Armor', etc.)."""
    rules = EFFECT_EXCLUDE_RULES.get(scope)
    if not rules:
        return list(effects)
    out: list[str] = []
    for entry in effects:
        name_part = entry.split(" - ", 1)[1].lower() if " - " in entry else entry.lower()
        if not any(kw in name_part for kw in rules):
            out.append(entry)
    return out


def validate_no_duplicate_effects(
    effects_by_id: dict[str, dict[str, str]],
    effects: list[dict[str, Any]],
    start_idx: int = 1,
) -> list[tuple[int, str]]:
    """Raise ValueError on duplicate effects across slots; return any Imbue slots."""
    seen_ids: dict[int, int] = {}
    seen_names: dict[str, tuple[int, str]] = {}
    imbue_slots: list[tuple[int, str]] = []
    for i in range(start_idx, len(effects)):
        eid = int(effects[i]["id"])
        if eid == 0xFFFFFFFF:
            continue
        if eid in seen_ids:
            raise ValueError(
                f"Duplicate effect ID in slot #{seen_ids[eid] + 1} and #{i + 1}. "
                "Nioh 2 will re-roll duplicate effects."
            )
        seen_ids[eid] = i
        hx = f"{eid & 0xFFFF:04X}"
        eff_name = str((effects_by_id.get(hx) or {}).get("Effect", "")).strip()
        if eff_name:
            norm = eff_name.lower()
            if norm in seen_names:
                prev_idx, prev_name = seen_names[norm]
                raise ValueError(
                    f"Duplicate effect '{prev_name}' in slot #{prev_idx + 1} and #{i + 1}. "
                    "Nioh 2 will re-roll duplicate effects."
                )
            seen_names[norm] = (i, eff_name)
            if norm.startswith("imbue "):
                imbue_slots.append((i + 1, eff_name))
    return imbue_slots


def swap_endian_hex(hex_str: str) -> str:
    """Swap 2-byte endianness of a 4-char hex string (e.g. '05E7' <-> 'E705')."""
    cleaned = hex_str.strip().upper()
    if not cleaned or len(cleaned) > 4:
        raise ValueError("Item ID must be 1 to 4 hex digits.")
    int(cleaned, 16)  # validate hex digits
    h = cleaned.zfill(4)
    return h[2:4] + h[0:2]


def read_le(buf: bytes | bytearray, offset: int, size: int) -> int:
    """Read little-endian unsigned integer."""
    if offset + size > len(buf):
        return 0
    return int.from_bytes(buf[offset : offset + size], "little")


def write_le(buf: bytearray, offset: int, value: int, size: int) -> None:
    """Write little-endian unsigned integer in place with bounds checking."""
    val = int(value)
    max_val = (1 << (8 * size)) - 1
    if val < 0 or val > max_val:
        raise ValueError(f"Value {val} out of range (0..{max_val})")
    if offset + size > len(buf):
        raise ValueError(f"Offset {offset} + {size} exceeds buffer size {len(buf)}")
    buf[offset : offset + size] = val.to_bytes(size, "little", signed=False)


_NON_FILTER_KEYS = {
    "Shift_L", "Shift_R", "Control_L", "Control_R", "Alt_L", "Alt_R",
    "Up", "Down", "Left", "Right", "Home", "End", "Prior", "Next",
    "Escape", "Return", "Tab",
}


def schedule_debounce(widget: tk.Misc, attr_name: str, fn: Any, event: tk.Event | None = None, delay_ms: int = 120) -> None:
    """Debounce callback execution on widget, skipping non-editing keys."""
    if event is not None and event.keysym in _NON_FILTER_KEYS:
        return
    prev = getattr(widget, attr_name, None)
    if prev is not None:
        try:
            widget.after_cancel(prev)
        except Exception:
            pass
    setattr(widget, attr_name, widget.after(delay_ms, fn))


class SearchableCombo(ttk.Combobox):
    """Combobox with live substring filtering on key release."""

    def __init__(self, master: tk.Widget, all_values: list[str], **kwargs: Any) -> None:
        super().__init__(master, **kwargs)
        self._all_values = list(all_values)
        self["values"] = self._all_values
        self.bind("<KeyRelease>", self._on_keyrelease)
        self.bind("<<ComboboxSelected>>", self._restore_all_values, add="+")
        self.bind("<FocusIn>", self._restore_all_values, add="+")

    def set_all_values(self, values: list[str]) -> None:
        self._all_values = list(values)
        self["values"] = self._all_values

    def _restore_all_values(self, _event: tk.Event) -> None:
        self["values"] = self._all_values

    def _on_keyrelease(self, event: tk.Event) -> None:
        if event.keysym in ("Up", "Down", "Left", "Right", "Return", "Escape", "Tab"):
            return
        typed = self.get().strip().lower()
        if not typed:
            self["values"] = self._all_values
        else:
            self["values"] = [v for v in self._all_values if typed in v.lower()]


class AddPickerModal(tk.Toplevel):
    """Dark-slate modal dialog for picking and adding Items or Gear."""

    def __init__(
        self,
        parent: tk.Widget,
        title: str,
        categories: list[str],
        items_provider: Any,
        mode: str,  # "item" or "gear"
        on_add: Any,
        show_rarity: bool = True,
    ) -> None:
        super().__init__(parent)
        self.title(title)
        self.configure(bg=COLORS["bg"])
        self.resizable(True, True)
        self.transient(parent.winfo_toplevel())
        self.grab_set()

        self.items_provider = items_provider
        self.mode = mode
        self.on_add = on_add
        self._current_values: list[str] = []

        outer = ttk.Frame(self, style="Card.TFrame", padding=16)
        outer.pack(fill="both", expand=True, padx=12, pady=12)
        outer.columnconfigure(0, weight=1)
        outer.rowconfigure(3, weight=1)

        ttk.Label(outer, text=title, style="CardTitle.TLabel", font=("Segoe UI Semibold", 12)).grid(
            row=0, column=0, sticky="w", pady=(0, 10)
        )

        # Row 1: Category + Search
        filter_row = ttk.Frame(outer, style="Card.TFrame")
        filter_row.grid(row=1, column=0, sticky="ew", pady=(0, 8))
        filter_row.columnconfigure(3, weight=1)

        ttk.Label(filter_row, text="Category:", style="Field.TLabel").grid(row=0, column=0, padx=(0, 6))
        self.cat_var = tk.StringVar(value=categories[0])
        self.cat_combo = ttk.Combobox(
            filter_row,
            textvariable=self.cat_var,
            state="readonly",
            values=categories,
            width=22,
        )
        self.cat_combo.grid(row=0, column=1, padx=(0, 12))
        self.cat_combo.bind("<<ComboboxSelected>>", self._on_category_change)

        ttk.Label(filter_row, text="Search:", style="Field.TLabel").grid(row=0, column=2, padx=(0, 6))
        self.search_var = tk.StringVar()
        self.search_entry = ttk.Entry(filter_row, textvariable=self.search_var, style="Modern.TEntry")
        self.search_entry.grid(row=0, column=3, sticky="ew")
        self.search_entry.bind("<KeyRelease>", lambda e: schedule_debounce(self, "_search_job", self._populate_list, e))
        ttk.Button(
            filter_row,
            text="×",
            style="Ghost.TButton",
            width=2,
            command=lambda: (self.search_var.set(""), self._populate_list()),
        ).grid(row=0, column=4, padx=(4, 0))

        # Row 2: Match count + quick Select All / Clear
        match_row = ttk.Frame(outer, style="Card.TFrame")
        match_row.grid(row=2, column=0, sticky="ew", pady=(0, 4))
        self.match_var = tk.StringVar(value="")
        ttk.Label(match_row, textvariable=self.match_var, style="Muted.TLabel").pack(side="left")
        ttk.Button(match_row, text="Clear", style="Ghost.TButton", width=6, command=self._clear_selection).pack(side="right")
        ttk.Button(match_row, text="Select All", style="Ghost.TButton", width=9, command=self._select_all).pack(side="right", padx=(0, 4))

        # Row 3: Scrollable Listbox
        list_frame = tk.Frame(outer, bg=COLORS["border"], bd=1)
        list_frame.grid(row=3, column=0, sticky="nsew", pady=(0, 10))
        list_frame.rowconfigure(0, weight=1)
        list_frame.columnconfigure(0, weight=1)

        self.listbox = tk.Listbox(
            list_frame,
            bg=COLORS["input"],
            fg=COLORS["text"],
            selectbackground=COLORS["selection"],
            selectforeground="#ffffff",
            selectmode=tk.EXTENDED,
            highlightthickness=0,
            bd=0,
            activestyle="none",
            font=("Segoe UI", 10),
            exportselection=False,
        )
        vsb = ttk.Scrollbar(list_frame, orient="vertical", command=self.listbox.yview)
        self.listbox.configure(yscrollcommand=vsb.set)
        self.listbox.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        self.listbox.bind("<<ListboxSelect>>", self._on_pick)
        self.listbox.bind("<Double-Button-1>", lambda _e: self._submit())

        # Row 4: Options (Qty/Level + Rarity)
        opt_row = ttk.Frame(outer, style="Card.TFrame")
        opt_row.grid(row=4, column=0, sticky="ew", pady=(0, 10))

        self.num_var = tk.StringVar(value="99" if mode == "item" else "50")
        num_label = "Quantity:" if mode == "item" else "Level:"
        ttk.Label(opt_row, text=num_label, style="Field.TLabel").pack(side="left", padx=(0, 6))
        self.num_entry = ttk.Entry(opt_row, textvariable=self.num_var, width=9, style="Modern.TEntry")
        self.num_entry.pack(side="left", padx=(0, 8))

        if mode == "item":
            for preset in (1, 10, 99, 999, 9999):
                ttk.Button(
                    opt_row,
                    text=str(preset),
                    style="Ghost.TButton",
                    width=4,
                    command=lambda v=preset: self.num_var.set(str(v)),
                ).pack(side="left", padx=(0, 4))

        self._show_rarity_opt = show_rarity
        self.rarity_var = tk.StringVar(value=RARITY_LABELS[0] if not show_rarity else (RARITY_LABELS[3] if mode == "gear" else RARITY_LABELS[1]))
        self.rarity_lbl = ttk.Label(opt_row, text="Rarity:", style="Field.TLabel")
        self.rarity_combo = ttk.Combobox(
            opt_row,
            textvariable=self.rarity_var,
            state="readonly",
            values=RARITY_LABELS,
            width=14,
        )
        if show_rarity and categories[0] != "Soul Core":
            self.rarity_lbl.pack(side="left", padx=(12, 6))
            self.rarity_combo.pack(side="left")

        # Row 5: Hint + Buttons
        foot = ttk.Frame(outer, style="Card.TFrame")
        foot.grid(row=5, column=0, sticky="ew")

        self.keep_open_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            foot,
            text="Keep open to add more",
            variable=self.keep_open_var,
            style="Card.TCheckbutton",
        ).pack(side="left")

        ttk.Button(foot, text="Cancel", style="Ghost.TButton", command=self.destroy).pack(side="right")
        self.add_btn_var = tk.StringVar(value="Add Item" if mode == "item" else "Add Gear")
        ttk.Button(foot, textvariable=self.add_btn_var, style="Accent.TButton", command=self._submit).pack(side="right", padx=(0, 8))

        self.status_var = tk.StringVar(value="")
        ttk.Label(outer, textvariable=self.status_var, style="Muted.TLabel").grid(row=6, column=0, sticky="w", pady=(6, 0))

        self.bind("<Escape>", lambda _e: self.destroy())
        self.bind("<Return>", self._on_return_key)

        self._populate_list()

        # Center over parent window
        top = parent.winfo_toplevel()
        w, h = 640, 520
        top.update_idletasks()
        x = top.winfo_rootx() + max(20, (top.winfo_width() - w) // 2)
        y = top.winfo_rooty() + max(20, (top.winfo_height() - h) // 2)
        self.geometry(f"{w}x{h}+{x}+{y}")
        self.minsize(540, 420)
        self.search_entry.focus_set()

    def _on_return_key(self, _ev: tk.Event) -> None:
        if isinstance(self.focus_get(), ttk.Button):
            return
        self._submit()

    def _on_category_change(self, _ev: tk.Event) -> None:
        cat = self.cat_var.get()
        if self.mode == "item":
            if cat == "Smithing Texts":
                self.num_var.set("1")
                self.rarity_var.set(RARITY_LABELS[3])
            elif cat == "Smithing Materials":
                self.num_var.set("999")
                self.rarity_var.set(RARITY_LABELS[3])
        if self._show_rarity_opt:
            if cat == "Soul Core":
                self.rarity_lbl.pack_forget()
                self.rarity_combo.pack_forget()
            elif not self.rarity_combo.winfo_manager():
                self.rarity_lbl.pack(side="left", padx=(12, 6))
                self.rarity_combo.pack(side="left")
        self._populate_list()

    def _populate_list(self) -> None:
        prev_sel = {self._current_values[i] for i in self.listbox.curselection() if i < len(self._current_values)}
        all_vals = self.items_provider(self.cat_var.get())
        q = self.search_var.get().strip().lower()
        if q:
            self._current_values = [v for v in all_vals if q in v.lower()]
        else:
            self._current_values = list(all_vals)
        self.listbox.delete(0, tk.END)
        for v in self._current_values:
            self.listbox.insert(tk.END, v)
        restored = [i for i, v in enumerate(self._current_values) if v in prev_sel]
        if restored:
            for i in restored:
                self.listbox.selection_set(i)
        elif self._current_values:
            self.listbox.selection_set(0)
        self._update_selection_label()

    def _select_all(self) -> None:
        if self._current_values:
            self.listbox.selection_set(0, tk.END)
            self._update_selection_label()

    def _clear_selection(self) -> None:
        self.listbox.selection_clear(0, tk.END)
        self._update_selection_label()

    def _update_selection_label(self) -> None:
        total = len(self._current_values)
        sel_cnt = len(self.listbox.curselection())
        base = f"{total} matching entries"
        self.match_var.set(f"{base}  •  {sel_cnt} selected" if sel_cnt > 1 else base)
        noun = "Items" if self.mode == "item" else "Gear"
        self.add_btn_var.set(f"Add {sel_cnt} {noun}" if sel_cnt > 1 else ("Add Item" if self.mode == "item" else "Add Gear"))

    def _on_pick(self, _ev: tk.Event) -> None:
        self._update_selection_label()
        sel = self.listbox.curselection()
        if not sel:
            return
        if len(sel) == 1:
            chosen = self._current_values[sel[0]]
            if self.mode == "item" and "smithing text" in chosen.lower():
                self.num_var.set("1")
                self.rarity_var.set(RARITY_LABELS[3])

    def _submit(self) -> None:
        sel = self.listbox.curselection()
        if not sel:
            messagebox.showwarning("No Selection", "Pick one or more entries from the list first.", parent=self)
            return
        chosen_list = [self._current_values[idx] for idx in sel]
        try:
            num = int(self.num_var.get().strip())
            if num < 1:
                raise ValueError("Value must be at least 1.")
            rarity = int(self.rarity_var.get().split(" - ", 1)[0].strip())
        except ValueError as exc:
            messagebox.showerror("Invalid Input", f"Enter a valid positive number and rarity ({exc}).", parent=self)
            return
        payload: Any = chosen_list[0] if len(chosen_list) == 1 else chosen_list
        ok, msg = self.on_add(payload, num, rarity, self)
        if ok:
            if self.keep_open_var.get():
                self.status_var.set(msg)
                if len(sel) == 1 and sel[0] + 1 < len(self._current_values):
                    self.listbox.selection_clear(0, tk.END)
                    self.listbox.selection_set(sel[0] + 1)
                    self.listbox.see(sel[0] + 1)
                else:
                    self.listbox.selection_clear(0, tk.END)
                self._update_selection_label()
            else:
                self.destroy()


class EffectPickerModal(tk.Toplevel):
    """Dark-slate modal dialog for searching and picking a special effect."""

    def __init__(
        self,
        parent: tk.Widget,
        slot_label: str,
        effects: list[str],
        on_pick: Any,
        default_scope: str = "All Effects",
    ) -> None:
        super().__init__(parent)
        self.title(f"Search Effect ({slot_label})")
        self.configure(bg=COLORS["bg"])
        self.resizable(True, True)
        self.transient(parent.winfo_toplevel())
        self.grab_set()

        self._raw_effects = list(effects)
        self._filtered: list[str] = []
        self.on_pick = on_pick

        outer = ttk.Frame(self, style="Card.TFrame", padding=16)
        outer.pack(fill="both", expand=True, padx=12, pady=12)
        outer.columnconfigure(0, weight=1)
        outer.rowconfigure(3, weight=1)

        ttk.Label(outer, text=f"Pick Special Effect ({slot_label})", style="CardTitle.TLabel", font=("Segoe UI Semibold", 11)).grid(
            row=0, column=0, sticky="w", pady=(0, 8)
        )

        s_row = ttk.Frame(outer, style="Card.TFrame")
        s_row.grid(row=1, column=0, sticky="ew", pady=(0, 6))
        s_row.columnconfigure(3, weight=1)
        scope_choices = [default_scope, "All Effects"] if default_scope != "All Effects" else ["All Effects", "Weapons", "Armor", "Accessories", "Soul Cores"]
        self.scope_var = tk.StringVar(value=default_scope)
        ttk.Label(s_row, text="Scope:", style="Field.TLabel").grid(row=0, column=0, padx=(0, 6))
        scope_cb = ttk.Combobox(s_row, textvariable=self.scope_var, state="readonly", values=scope_choices, width=18)
        scope_cb.grid(row=0, column=1, padx=(0, 10))
        scope_cb.bind("<<ComboboxSelected>>", lambda _e: self._populate())
        ttk.Label(s_row, text="Search:", style="Field.TLabel").grid(row=0, column=2, padx=(0, 6))
        self.search_var = tk.StringVar()
        self.search_entry = ttk.Entry(s_row, textvariable=self.search_var, style="Modern.TEntry")
        self.search_entry.grid(row=0, column=3, sticky="ew")
        self.search_entry.bind("<KeyRelease>", lambda e: schedule_debounce(self, "_search_job", self._populate, e))
        ttk.Button(
            s_row,
            text="×",
            style="Ghost.TButton",
            width=2,
            command=lambda: (self.search_var.set(""), self._populate()),
        ).grid(row=0, column=4, padx=(4, 0))

        self.count_var = tk.StringVar(value="")
        ttk.Label(outer, textvariable=self.count_var, style="Muted.TLabel").grid(row=2, column=0, sticky="w", pady=(0, 4))
        ttk.Label(
            outer,
            text="Input guide: % or decimal caps use x10 (80 = 8.0%)  •  Grades: 0=D-, 6=B-, 11=A+, 14=AA+  •  Integers: 1:1",
            style="Muted.TLabel",
        ).grid(row=5, column=0, sticky="w", pady=(6, 0))

        list_frame = tk.Frame(outer, bg=COLORS["border"], bd=1)
        list_frame.grid(row=3, column=0, sticky="nsew", pady=(0, 10))
        list_frame.rowconfigure(0, weight=1)
        list_frame.columnconfigure(0, weight=1)

        self.listbox = tk.Listbox(
            list_frame,
            bg=COLORS["input"],
            fg=COLORS["text"],
            selectbackground=COLORS["selection"],
            selectforeground="#ffffff",
            highlightthickness=0,
            bd=0,
            activestyle="none",
            font=("Segoe UI", 10),
            exportselection=False,
        )
        vsb = ttk.Scrollbar(list_frame, orient="vertical", command=self.listbox.yview)
        self.listbox.configure(yscrollcommand=vsb.set)
        self.listbox.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        self.listbox.bind("<Double-Button-1>", lambda _e: self._select())

        foot = ttk.Frame(outer, style="Card.TFrame")
        foot.grid(row=4, column=0, sticky="ew")
        ttk.Button(foot, text="Clear (Empty)", style="Danger.TButton", command=self._clear).pack(side="left")
        ttk.Button(foot, text="Cancel", style="Ghost.TButton", command=self.destroy).pack(side="right")
        ttk.Button(foot, text="Select Effect", style="Accent.TButton", command=self._select).pack(side="right", padx=(0, 8))

        self.bind("<Escape>", lambda _e: self.destroy())
        self.bind("<Return>", self._on_return_key)

        self._populate()

        top = parent.winfo_toplevel()
        w, h = 580, 480
        top.update_idletasks()
        x = top.winfo_rootx() + max(20, (top.winfo_width() - w) // 2)
        y = top.winfo_rooty() + max(20, (top.winfo_height() - h) // 2)
        self.geometry(f"{w}x{h}+{x}+{y}")
        self.minsize(480, 380)
        self.search_entry.focus_set()

    def _on_return_key(self, _ev: tk.Event) -> None:
        if isinstance(self.focus_get(), ttk.Button):
            return
        self._select()

    def _populate(self) -> None:
        scoped = ["FFFFFFFF - Empty"] + filter_effects_for_scope(self._raw_effects, self.scope_var.get())
        q = self.search_var.get().strip().lower()
        if q:
            self._filtered = [e for e in scoped if q in e.lower()]
        else:
            self._filtered = scoped
        self.listbox.delete(0, tk.END)
        for item in self._filtered:
            self.listbox.insert(tk.END, item)
        self.count_var.set(f"{len(self._filtered)} effects")
        if self._filtered:
            self.listbox.selection_set(0)

    def _select(self) -> None:
        sel = self.listbox.curselection()
        if not sel:
            return
        self.on_pick(self._filtered[sel[0]])
        self.destroy()

    def _clear(self) -> None:
        self.on_pick("FFFFFFFF - Empty")
        self.destroy()


class SaveDocument:
    """Handles loading, parsing, modifying, and saving Nioh 2 save files."""

    def __init__(self, base_dir: Path) -> None:
        self.base_dir = base_dir
        self.file_path: Path | None = None
        self.mode: str = ""  # "PS4" or "PC"
        self.already_decrypted: bool = False
        self.data: bytearray = bytearray()
        self.dirty: bool = False

        self.items_db: dict[str, dict[str, str]] = {}
        self.effects_db: list[dict[str, str]] = []
        self.effects_by_id: dict[str, dict[str, str]] = {}
        self.effect_dropdown: list[str] = []
        self.effect_dropdown_by_id: dict[str, str] = {}
        self.consumable_dropdown: list[str] = []
        self.gear_dropdown: list[str] = []
        self._load_databases()

    @staticmethod
    def is_gear_type(item_type: str) -> bool:
        return (
            item_type == "Weapon"
            or item_type.startswith("Armor - ")
            or item_type in ("Accessory", "Soul Core")
        )

    @staticmethod
    def is_consumable_type(item_type: str) -> bool:
        return item_type in ("Usable Items", "Smithing Materials", "Key Items", "Projectiles")

    def _load_databases(self) -> None:
        items_path = self.base_dir / "assets" / "items.json"
        effects_path = self.base_dir / "assets" / "effects.json"

        if items_path.exists() and effects_path.exists():
            with open(items_path, "r", encoding="utf-8") as f:
                self.items_db = {k.upper(): v for k, v in json.load(f).items()}
            with open(effects_path, "r", encoding="utf-8") as f:
                self.effects_db = json.load(f)
        elif EMBEDDED_DB_B85:
            raw_json = zlib.decompress(base64.b85decode(EMBEDDED_DB_B85)).decode("utf-8")
            bundle = json.loads(raw_json)
            self.items_db = {k.upper(): v for k, v in bundle.get("items", {}).items()}
            self.effects_db = bundle.get("effects", [])

        self.consumable_dropdown = sorted(
            f"{k} - {v.get('name', 'Unknown')} ({v.get('type', '?')})"
            for k, v in self.items_db.items()
            if self.is_consumable_type(v.get("type", ""))
        )
        self.gear_dropdown = sorted(
            f"{k} - {v.get('name', 'Unknown')} ({v.get('type', '?')})"
            for k, v in self.items_db.items()
            if self.is_gear_type(v.get("type", ""))
        )
        self.effects_by_id = {
            str(e.get("id", "")).upper(): e
            for e in self.effects_db
            if e.get("id")
        }
        self.effect_dropdown = []
        self.effect_dropdown_by_id = {}
        for e in self.effects_db:
            eid_hex = str(e.get("id", "")).upper()
            label = (
                f"{eid_hex} - {e.get('Effect', 'Unknown')}  [Cap: {e['CAP']}]"
                if e.get("CAP")
                else f"{eid_hex} - {e.get('Effect', 'Unknown')}"
            )
            self.effect_dropdown.append(label)
            if eid_hex:
                self.effect_dropdown_by_id.setdefault(eid_hex, label)

    def filtered_consumable_dropdown(self, category: str) -> list[str]:
        if category == "Smithing Texts":
            return sorted(
                f"{k} - {v.get('name', 'Unknown')} ({v.get('type', '?')})"
                for k, v in self.items_db.items()
                if v.get("name", "").lower().startswith("smithing text")
            )
        if category in ("All Items & Mats", ""):
            return self.consumable_dropdown
        return sorted(
            f"{k} - {v.get('name', 'Unknown')} ({v.get('type', '?')})"
            for k, v in self.items_db.items()
            if v.get("type", "") == category
        )

    def filtered_gear_dropdown(self, category: str) -> list[str]:
        if category in ("All Gear", ""):
            return self.gear_dropdown
        if category == "All Armor":
            return sorted(
                f"{k} - {v.get('name', 'Unknown')} ({v.get('type', '?')})"
                for k, v in self.items_db.items()
                if v.get("type", "").startswith("Armor - ")
            )
        if category == "All Accessories & Cores":
            return sorted(
                f"{k} - {v.get('name', 'Unknown')} ({v.get('type', '?')})"
                for k, v in self.items_db.items()
                if v.get("type", "") in ("Accessory", "Soul Core")
            )
        return sorted(
            f"{k} - {v.get('name', 'Unknown')} ({v.get('type', '?')})"
            for k, v in self.items_db.items()
            if v.get("type", "") == category
        )

    def next_item_seq(self) -> int:
        """Return next unique acquisition sequence ID (+32) across all item/gear tables."""
        max_seq = 0
        for start, size, slots in (
            (WEAPON_START, WEAPON_SIZE, WEAPON_SLOTS),
            (ITEM_START, ITEM_SIZE, ITEM_SLOTS),
            (STOREHOUSE_GEAR_START, STOREHOUSE_GEAR_SIZE, STOREHOUSE_GEAR_SLOTS),
            (STOREHOUSE_ITEM_START, STOREHOUSE_ITEM_SIZE, STOREHOUSE_ITEM_SLOTS),
        ):
            if len(self.data) < start + size:
                continue
            for slot in range(slots):
                off = start + slot * size
                if off + 36 > len(self.data):
                    break
                if read_le(self.data, off, 2) not in (0, 0xFFFF):
                    seq = read_le(self.data, off + 32, 4)
                    if seq > max_seq:
                        max_seq = seq
        return max_seq + 1

    def is_known_item(self, item_id_1: int) -> bool:
        """Return True if item_id_1 resolves to a known entry in items_db."""
        if item_id_1 in (0, 0xFFFF):
            return False
        swapped = swap_endian_hex(f"{item_id_1:04X}")
        return swapped in self.items_db

    def lookup_item(self, item_id_1: int) -> tuple[str, str, str]:
        """Return (display_hex, name, type) for a raw little-endian item_id_1."""
        if item_id_1 == 0:
            return ("0000", "Empty", "-")
        swapped = swap_endian_hex(f"{item_id_1:04X}")
        info = self.items_db.get(swapped)
        if info:
            return (swapped, info.get("name", "Unknown"), info.get("type", "?"))
        return (swapped, f"Unknown ({swapped})", "?")

    def load(self, path: Path) -> None:
        name = path.name.upper()
        with open(path, "rb") as f:
            raw = f.read()

        # Plaintext detection works regardless of filename:
        #   PC SAVEDATA.BIN / decr_SAVEDATA.BIN: 00000000 at offset 328 (0x148)
        #   PS4 APP.BIN: 00000000 at offset 0
        is_plain_pc = len(raw) >= PS4_PADDING + 4 and raw[PS4_PADDING : PS4_PADDING + 4] == b"\x00\x00\x00\x00" and raw[:4] != b"\x00\x00\x00\x00"
        is_plain_ps4 = raw[:4] == b"\x00\x00\x00\x00"

        if is_plain_pc or ("SAVEDATA" in name and name.endswith(".BIN")):
            self.mode = "PC"
            if is_plain_pc:
                self.already_decrypted = True
                self.data = bytearray(raw)
            else:
                pc_dir = self.base_dir / "assets" / "pc"
                pc_exe = pc_dir / "pc.exe"
                if not pc_exe.exists():
                    raise FileNotFoundError(
                        "This PC SAVEDATA.BIN appears encrypted.\n"
                        "Please decrypt it first (e.g. decr_SAVEDATA.BIN) before opening."
                    )
                temp_in = pc_dir / "SAVEDATA.BIN"
                temp_out = pc_dir / "decr_SAVEDATA.BIN"
                try:
                    shutil.copy2(path, temp_in)
                    subprocess.run(
                        [str(pc_exe)],
                        input="SAVEDATA.BIN\n",
                        text=True,
                        cwd=str(pc_dir),
                        check=True,
                    )
                    with open(temp_out, "rb") as f:
                        self.data = bytearray(f.read())
                finally:
                    for tmp in (temp_in, temp_out):
                        if tmp.exists():
                            tmp.unlink()
                self.already_decrypted = False
        elif is_plain_ps4 or name == "APP.BIN" or len(raw) == 2715104:
            self.mode = "PS4"
            if is_plain_ps4:
                self.already_decrypted = True
                self.data = bytearray(b"\x00" * PS4_PADDING + raw)
            else:
                ps4_dir = self.base_dir / "assets" / "ps4"
                ps4_exe = ps4_dir / "ps4.exe"
                if not ps4_exe.exists():
                    raise FileNotFoundError(
                        "This PS4 APP.BIN appears encrypted.\n"
                        "Please decrypt it first (or place ps4.exe in assets/ps4/)."
                    )
                temp_in = ps4_dir / "APP.BIN"
                temp_out = ps4_dir / "APP.BIN_out.bin"
                try:
                    shutil.copy2(path, temp_in)
                    subprocess.run([str(ps4_exe), "APP.BIN"], cwd=str(ps4_dir), check=True)
                    with open(temp_out, "rb") as f:
                        dec = f.read()
                finally:
                    for tmp in (temp_in, temp_out):
                        if tmp.exists():
                            tmp.unlink()
                self.already_decrypted = False
                self.data = bytearray(b"\x00" * PS4_PADDING + dec)
        else:
            raise ValueError(
                "Unsupported file. Please select a decrypted PS4 APP.BIN or PC SAVEDATA.BIN."
            )

        self.file_path = path
        self.dirty = False

    def save(self, target_path: Path | None = None, make_backup: bool = True) -> Path:
        if not self.data:
            raise RuntimeError("No save file loaded.")
        out_path = target_path or self.file_path
        if out_path is None:
            raise RuntimeError("No target path specified.")

        if make_backup and out_path.exists():
            bak_path = out_path.with_suffix(out_path.suffix + ".bak")
            if not bak_path.exists():
                shutil.copy2(out_path, bak_path)
            else:
                shutil.copy2(out_path, out_path.with_suffix(out_path.suffix + ".last.bak"))

        if self.mode == "PS4":
            payload = bytes(self.data[PS4_PADDING:])
            if self.already_decrypted:
                with open(out_path, "wb") as f:
                    f.write(payload)
            else:
                ps4_dir = self.base_dir / "assets" / "ps4"
                ps4_exe = ps4_dir / "ps4.exe"
                temp_in = ps4_dir / "APP.BIN_out.bin"
                temp_out = ps4_dir / "APP.BIN_out.bin_out.bin"
                try:
                    with open(temp_in, "wb") as f:
                        f.write(payload)
                    subprocess.run([str(ps4_exe), temp_in.name], cwd=str(ps4_dir), check=True)
                    shutil.copy2(temp_out, out_path)
                finally:
                    for tmp in (temp_in, temp_out):
                        if tmp.exists():
                            tmp.unlink()
        else:
            if self.already_decrypted:
                with open(out_path, "wb") as f:
                    f.write(self.data)
            else:
                pc_dir = self.base_dir / "assets" / "pc"
                pc_exe = pc_dir / "pc.exe"
                if not pc_exe.exists():
                    raise FileNotFoundError(
                        "Cannot re-encrypt PC save: assets/pc/pc.exe not found."
                    )
                temp_in = pc_dir / "decr_SAVEDATA.BIN"
                temp_out = pc_dir / "decr_decr_SAVEDATA.BIN"
                try:
                    with open(temp_in, "wb") as f:
                        f.write(self.data)
                    subprocess.run(
                        [str(pc_exe)],
                        input="decr_SAVEDATA.BIN\n",
                        text=True,
                        cwd=str(pc_dir),
                        check=True,
                    )
                    shutil.copy2(temp_out, out_path)
                finally:
                    for tmp in (temp_in, temp_out):
                        if tmp.exists():
                            tmp.unlink()

        self.file_path = out_path
        self.dirty = False
        return out_path

    # -- Item / Storehouse helpers (136-byte slots) -------------------------
    def parse_item_table(self, start: int, size: int, slots: int) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        if len(self.data) < start + size:
            return rows
        for slot in range(slots):
            off = start + slot * size
            if off + 8 > len(self.data):
                break
            id1 = read_le(self.data, off, 2)
            id2 = read_le(self.data, off + 2, 2)
            qty = read_le(self.data, off + 4, 4)
            rows.append(
                {
                    "slot": slot,
                    "offset": off,
                    "item_id_1": id1,
                    "item_id_2": id2,
                    "quantity": qty,
                }
            )
        return rows

    def write_item_slot(self, start: int, size: int, slot: int, id1: int, id2: int, qty: int) -> None:
        off = start + slot * size
        write_le(self.data, off, id1, 2)
        write_le(self.data, off + 2, id2, 2)
        write_le(self.data, off + 4, qty, 4)
        self.dirty = True

    def init_item_slot(
        self,
        start: int,
        size: int,
        slot: int,
        id1: int,
        qty: int,
        rarity: int = 1,
        is_smithing_text: bool = False,
    ) -> None:
        """Initialize a brand-new consumable/material/key item slot with valid game metadata."""
        off = start + slot * size
        seq = self.next_item_seq()
        self.data[off : off + size] = b"\x00" * size
        write_le(self.data, off, id1, 2)
        write_le(self.data, off + 2, id1, 2)
        write_le(self.data, off + 4, qty, 4)
        # Flag +16: 0x42 matches a real unread Smithing Text (verified in maxed.BIN); 0x00 for normal items
        write_le(self.data, off + 16, 0x42 if is_smithing_text else 0x00, 4)
        write_le(self.data, off + 20, 3 if is_smithing_text else (rarity & 0xFF), 1)
        self.data[off + 24 : off + 28] = b"\x88\x13\xff\x00"
        write_le(self.data, off + 32, seq, 4)
        self.dirty = True

    def init_gear_slot(
        self,
        slot: int,
        id1: int,
        level: int,
        rarity: int,
        item_type: str,
        start: int = WEAPON_START,
        size: int = WEAPON_SIZE,
    ) -> dict[str, Any]:
        """Initialize a brand-new Weapon/Armor/Accessory/Soul Core slot (144B carried or 136B storehouse)."""
        off = start + slot * size
        seq = self.next_item_seq()
        is_soul_core = item_type == "Soul Core"
        self.data[off : off + size] = b"\x00" * size
        write_le(self.data, off, id1, 2)
        write_le(self.data, off + 2, id1, 2)
        write_le(self.data, off + 4, 1, 2)
        write_le(self.data, off + 6, level, 2)
        write_le(self.data, off + 8, level, 2)
        write_le(self.data, off + 10, 0, 2)
        write_le(self.data, off + 12, 0, 4)
        # Owned gear flag: 0x2000 for Soul Cores, 0x80 for Weapons/Armor/Accessories (verified in APP.BIN)
        write_le(self.data, off + 16, 0x2000 if is_soul_core else 0x80, 4)
        write_le(self.data, off + 20, 0xFF if is_soul_core else (rarity & 0xFF), 1)
        self.data[off + 24 : off + 28] = b"\x88\x13\xff\x00"
        write_le(self.data, off + 32, seq, 4)
        effects = []
        for i in range(7):
            e_off = off + 36 + i * 12
            write_le(self.data, e_off, 0xFFFFFFFF, 4)
            write_le(self.data, e_off + 4, 0, 4)
            write_le(self.data, e_off + 8, 0, 2)
            write_le(self.data, e_off + 10, 0, 2)
            effects.append({"id": 0xFFFFFFFF, "mag": 0, "f1": 0, "f2": 0})
        write_le(self.data, off + 120, 0xFFFFFFFF, 4)
        self.dirty = True
        return {
            "slot": slot,
            "offset": off,
            "item_id_1": id1,
            "item_id_2": id1,
            "quantity": 1,
            "level": level,
            "level_start": level,
            "higher_mod": 0,
            "fam": 0,
            "tier": 0xFF if is_soul_core else (rarity & 0xFF),
            "yokai_gauge": 5000,
            "rcmd_level": 0xFF,
            "remodel_type": 0,
            "attempts": 0,
            "effects": effects,
        }

    def clear_gear_slot(
        self,
        slot: int,
        start: int = WEAPON_START,
        size: int = WEAPON_SIZE,
    ) -> None:
        """Reset a gear slot back to the authentic empty-slot layout."""
        off = start + slot * size
        self.data[off : off + size] = b"\x00" * size
        write_le(self.data, off + 16, 0x02, 4)
        write_le(self.data, off + 20, 0xFF, 1)
        self.data[off + 24 : off + 28] = b"\x88\x13\xff\x00"
        write_le(self.data, off + 40, 0xFFFFFFFF, 4)
        write_le(self.data, off + 44, 0xFFFFFFFF, 4)
        write_le(self.data, off + 48, 0xFFFFFFFF, 4)
        self.dirty = True

    def clear_item_slot(self, start: int, size: int, slot: int) -> None:
        off = start + slot * size
        self.data[off : off + size] = b"\x00" * size
        write_le(self.data, off + 16, 0x02, 4)
        write_le(self.data, off + 20, 0xFF, 1)
        self.data[off + 24 : off + 28] = b"\x88\x13\xff\x00"
        self.dirty = True

    # -- Gear helpers (144-byte carried / 136-byte storehouse slots) --------
    def parse_gear_table(
        self,
        start: int = WEAPON_START,
        size: int = WEAPON_SIZE,
        slots: int = WEAPON_SLOTS,
    ) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        if len(self.data) < start + size:
            return rows
        for slot in range(slots):
            off = start + slot * size
            if off + size > len(self.data):
                break
            id1 = read_le(self.data, off, 2)
            effects = []
            for i in range(7):
                e_off = off + 36 + i * 12
                effects.append(
                    {
                        "id": read_le(self.data, e_off, 4),
                        "mag": read_le(self.data, e_off + 4, 4),
                        "f1": read_le(self.data, e_off + 8, 2),
                        "f2": read_le(self.data, e_off + 10, 2),
                    }
                )
            rows.append(
                {
                    "slot": slot,
                    "offset": off,
                    "item_id_1": id1,
                    "item_id_2": read_le(self.data, off + 2, 2),
                    "quantity": read_le(self.data, off + 4, 2),
                    "level": read_le(self.data, off + 6, 2),
                    "level_start": read_le(self.data, off + 8, 2),
                    "higher_mod": read_le(self.data, off + 10, 2),
                    "fam": read_le(self.data, off + 12, 4),
                    "tier": read_le(self.data, off + 20, 1),
                    "yokai_gauge": read_le(self.data, off + 24, 2),
                    "rcmd_level": read_le(self.data, off + 26, 1),
                    "remodel_type": read_le(self.data, off + 28, 2),
                    "attempts": read_le(self.data, off + 30, 2),
                    "effects": effects,
                }
            )
        return rows

    def parse_weapons(self) -> list[dict[str, Any]]:
        return self.parse_gear_table(WEAPON_START, WEAPON_SIZE, WEAPON_SLOTS)

    def write_gear_slot(
        self,
        w: dict[str, Any],
        start: int = WEAPON_START,
        size: int = WEAPON_SIZE,
    ) -> None:
        off = start + w["slot"] * size
        write_le(self.data, off, w["item_id_1"], 2)
        write_le(self.data, off + 2, w["item_id_2"], 2)
        write_le(self.data, off + 4, w["quantity"], 2)
        write_le(self.data, off + 6, w["level"], 2)
        write_le(self.data, off + 8, w["level_start"], 2)
        write_le(self.data, off + 10, w["higher_mod"], 2)
        write_le(self.data, off + 12, w["fam"], 4)
        write_le(self.data, off + 20, w["tier"], 1)
        write_le(self.data, off + 24, w["yokai_gauge"], 2)
        write_le(self.data, off + 26, w["rcmd_level"], 1)
        write_le(self.data, off + 28, w["remodel_type"], 2)
        write_le(self.data, off + 30, w["attempts"], 2)
        for i, eff in enumerate(w["effects"]):
            e_off = off + 36 + i * 12
            write_le(self.data, e_off, eff["id"], 4)
            write_le(self.data, e_off + 4, eff["mag"], 4)
            write_le(self.data, e_off + 8, eff["f1"], 2)
            write_le(self.data, e_off + 10, eff["f2"], 2)
        self.dirty = True

    def write_weapon(self, w: dict[str, Any]) -> None:
        self.write_gear_slot(w, WEAPON_START, WEAPON_SIZE)

    # -- Scroll helpers (248-byte slots) ------------------------------------
    def parse_scrolls(self) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        if len(self.data) < SCROLL_START + SCROLL_SIZE:
            return rows
        for slot in range(SCROLL_SLOTS):
            off = SCROLL_START + slot * SCROLL_SIZE
            if off + SCROLL_SIZE > len(self.data):
                break
            id1 = read_le(self.data, off, 2)
            effects = []
            for i in range(7):
                e_off = off + 40 + i * 12
                effects.append(
                    {
                        "id": read_le(self.data, e_off, 4),
                        "mag": read_le(self.data, e_off + 4, 4),
                    }
                )
            rows.append(
                {
                    "slot": slot,
                    "offset": off,
                    "item_id_1": id1,
                    "item_id_2": read_le(self.data, off + 2, 2),
                    "level_1": read_le(self.data, off + 6, 2),
                    "level_2": read_le(self.data, off + 8, 2),
                    "locked": read_le(self.data, off + 18, 1),
                    "tier": read_le(self.data, off + 20, 1),
                    "attempts": read_le(self.data, off + 32, 1),
                    "effects": effects,
                }
            )
        return rows

    def write_scroll(self, s: dict[str, Any]) -> None:
        off = SCROLL_START + s["slot"] * SCROLL_SIZE
        write_le(self.data, off, s["item_id_1"], 2)
        write_le(self.data, off + 2, s["item_id_2"], 2)
        write_le(self.data, off + 6, s["level_1"], 2)
        write_le(self.data, off + 8, s["level_2"], 2)
        write_le(self.data, off + 18, s["locked"], 1)
        write_le(self.data, off + 20, s["tier"], 1)
        write_le(self.data, off + 32, s["attempts"], 1)
        for i, eff in enumerate(s["effects"]):
            e_off = off + 40 + i * 12
            write_le(self.data, e_off, eff["id"], 4)
            write_le(self.data, e_off + 4, eff["mag"], 4)
        self.dirty = True

    def clear_scroll_slot(self, slot: int) -> None:
        """Reset a scroll slot cleanly."""
        off = SCROLL_START + slot * SCROLL_SIZE
        self.data[off : off + SCROLL_SIZE] = b"\x00" * SCROLL_SIZE
        write_le(self.data, off, 0xFFFF, 2)
        for i in range(7):
            write_le(self.data, off + 40 + i * 12, 0xFFFFFFFF, 4)
        self.dirty = True


class ItemTableTab(ttk.Frame):
    """Reusable modern split-pane tab for Storehouse and Carried Inventory."""

    def __init__(
        self,
        parent: ttk.Notebook,
        app: "Nioh2ModernApp",
        title: str,
        start_offset: int,
        slot_size: int,
        slot_count: int,
        allow_add: bool = True,
    ) -> None:
        super().__init__(parent, style="Bg.TFrame")
        self.app = app
        self.title_name = title
        self.start_offset = start_offset
        self.slot_size = slot_size
        self.slot_count = slot_count
        self.allow_add = allow_add

        self.rows: list[dict[str, Any]] = []
        self.selected_slot: int | None = None
        self.checked_slots: set[int] = set()
        self.filter_var = tk.StringVar()
        self.cat_filter_var = tk.StringVar(value="All Categories")
        self.count_var = tk.StringVar(value="0 items")
        self._sort_col: str = "slot"
        self._sort_desc: bool = False
        self._pending_edit: bool = False
        self._suspend_pending: bool = False

        self._build_ui()

    def _build_ui(self) -> None:
        # Top toolbar
        bar = ttk.Frame(self, style="Surface.TFrame", padding=(12, 10))
        bar.pack(fill="x", padx=12, pady=(12, 8))

        ttk.Label(bar, text="Search:", style="SurfaceMuted.TLabel").pack(side="left", padx=(0, 6))
        self.search_entry = ttk.Entry(bar, textvariable=self.filter_var, width=24, style="Modern.TEntry")
        self.search_entry.pack(side="left", padx=(0, 4))
        self.search_entry.bind("<KeyRelease>", lambda e: schedule_debounce(self, "_search_job", self.refresh_tree, e))
        ttk.Button(
            bar,
            text="×",
            style="Ghost.TButton",
            width=2,
            command=lambda: (self.filter_var.set(""), self.refresh_tree()),
        ).pack(side="left", padx=(0, 8))

        ttk.Label(bar, text="Filter:", style="SurfaceMuted.TLabel").pack(side="left", padx=(0, 6))
        self.cat_filter_combo = ttk.Combobox(
            bar,
            textvariable=self.cat_filter_var,
            state="readonly",
            values=["All Categories", "Smithing Materials", "Smithing Texts", "Usable Items", "Key Items", "Projectiles"],
            width=18,
        )
        self.cat_filter_combo.pack(side="left", padx=(0, 6))
        self.cat_filter_combo.bind("<<ComboboxSelected>>", lambda _e: self.refresh_tree())

        ttk.Button(bar, text="Clear", style="Ghost.TButton", command=self._clear_filter).pack(side="left", padx=(0, 12))
        ttk.Label(bar, textvariable=self.count_var, style="Badge.TLabel").pack(side="left")

        self.clear_checks_btn = ttk.Button(
            bar, text="Clear Checks", style="Ghost.TButton", command=self._clear_all_checks
        )

        if self.allow_add:
            ttk.Button(
                bar,
                text="+ Add Item...",
                style="Accent.TButton",
                command=self._open_add_modal,
            ).pack(side="right", padx=(8, 0))

        ttk.Button(
            bar,
            text="Max All to 9999",
            style="Ghost.TButton",
            command=self._max_all,
        ).pack(side="right")
        self.max_sel_btn = ttk.Button(
            bar,
            text="Max Selected (9999)",
            style="Ghost.TButton",
            command=self._max_selected,
        )
        self.max_sel_btn.pack(side="right", padx=(0, 8))

        # Main split pane
        body = ttk.Frame(self, style="Bg.TFrame")
        body.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        body.columnconfigure(0, weight=3)
        body.columnconfigure(1, weight=2)
        body.rowconfigure(0, weight=1)

        # Left: Treeview card
        left_card = ttk.Frame(body, style="Card.TFrame", padding=10)
        left_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        left_card.rowconfigure(0, weight=1)
        left_card.columnconfigure(0, weight=1)

        cols = ("check", "slot", "id", "name", "type", "quantity")
        self.tree = ttk.Treeview(
            left_card,
            columns=cols,
            show="headings",
            selectmode="extended",
            style="Modern.Treeview",
        )
        self.tree.heading("check", text="☐")
        for col, title in (
            ("slot", "Slot"),
            ("id", "ID"),
            ("name", "Item Name"),
            ("type", "Category"),
            ("quantity", "Quantity"),
        ):
            self.tree.heading(col, text=title, command=lambda c=col: self._sort_by(c))

        self.tree.column("check", width=36, anchor="center", stretch=False)
        self.tree.column("slot", width=55, anchor="center", stretch=False)
        self.tree.column("id", width=70, anchor="center", stretch=False)
        self.tree.column("name", width=240, anchor="w")
        self.tree.column("type", width=145, anchor="w")
        self.tree.column("quantity", width=90, anchor="e", stretch=False)

        self.tree.tag_configure("even", background=COLORS["input"])
        self.tree.tag_configure("odd", background=COLORS["row_alt"])
        for r_idx, r_col in RARITY_COLORS.items():
            self.tree.tag_configure(f"rarity_{r_idx}", foreground=r_col)

        vsb = ttk.Scrollbar(left_card, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        self.tree.bind("<<TreeviewSelect>>", self._on_select)
        self.tree.bind("<Button-1>", self._on_tree_click)
        self.tree.bind("<Double-1>", self._on_double_click)
        self.tree.bind("<space>", self._on_space_toggle)

        # Right: Editor card
        right_card = ttk.Frame(body, style="Card.TFrame", padding=16)
        right_card.grid(row=0, column=1, sticky="nsew")

        ttk.Label(right_card, text="Selected Item", style="CardTitle.TLabel").pack(anchor="w", pady=(0, 10))

        self.sel_info_var = tk.StringVar(value="Select an item on the left to edit.")
        ttk.Label(right_card, textvariable=self.sel_info_var, style="Muted.TLabel", wraplength=320).pack(
            anchor="w", pady=(0, 12)
        )

        form = ttk.Frame(right_card, style="Card.TFrame")
        form.pack(fill="x")
        form.columnconfigure(1, weight=1)

        ttk.Label(form, text="Slot Index", style="Field.TLabel").grid(row=0, column=0, sticky="w", pady=6, padx=(0, 10))
        self.slot_var = tk.StringVar()
        ttk.Entry(form, textvariable=self.slot_var, state="readonly", style="Modern.TEntry").grid(
            row=0, column=1, sticky="ew", pady=6
        )

        ttk.Label(form, text="Item ID (Hex)", style="Field.TLabel").grid(row=1, column=0, sticky="w", pady=6, padx=(0, 10))
        self.id_var = tk.StringVar()
        self.id_var.trace_add("write", self._mark_pending)
        ttk.Entry(form, textvariable=self.id_var, style="Modern.TEntry").grid(row=1, column=1, sticky="ew", pady=6)

        ttk.Label(form, text="Quantity", style="Field.TLabel").grid(row=2, column=0, sticky="w", pady=6, padx=(0, 10))
        self.qty_var = tk.StringVar()
        self.qty_var.trace_add("write", self._mark_pending)
        self.qty_entry = ttk.Entry(form, textvariable=self.qty_var, style="Modern.TEntry")
        self.qty_entry.grid(row=2, column=1, sticky="ew", pady=6)
        self.qty_entry.bind("<Return>", lambda _e: self._apply_edit())

        # Quick quantity presets
        presets = ttk.Frame(right_card, style="Card.TFrame")
        presets.pack(fill="x", pady=(8, 12))
        for val in (10, 99, 500, 999, 9999):
            ttk.Button(
                presets,
                text=str(val),
                style="Ghost.TButton",
                width=5,
                command=lambda v=val: self.qty_var.set(str(v)),
            ).pack(side="left", padx=(0, 6))

        actions = ttk.Frame(right_card, style="Card.TFrame")
        actions.pack(fill="x", pady=(4, 16))
        ttk.Button(actions, text="Apply Changes", style="Accent.TButton", command=self._apply_edit).pack(
            side="left", padx=(0, 8)
        )
        self.delete_btn = ttk.Button(
            actions, text="Delete Item", style="Danger.TButton", command=self._delete_selected
        )
        self.delete_btn.pack(side="left")

        if self.allow_add:
            ttk.Separator(right_card, orient="horizontal").pack(fill="x", pady=12)
            ttk.Label(
                right_card,
                text="Tip: Click '+ Add Item...' above to add Smithing Materials, Smithing Texts, or Usables.\n"
                "Weapons, Armor, Accessories, and Soul Cores are managed on their own tabs.",
                style="Muted.TLabel",
                wraplength=340,
            ).pack(anchor="w")

    def _mark_pending(self, *_args: Any) -> None:
        if not self._suspend_pending and self.selected_slot is not None:
            self._pending_edit = True

    def reload(self) -> None:
        self._suspend_pending = True
        try:
            self.rows = self.app.doc.parse_item_table(self.start_offset, self.slot_size, self.slot_count)
            self.selected_slot = None
            self.checked_slots.clear()
            self.filter_var.set("")
            self.cat_filter_var.set("All Categories")
            present_cats = sorted(
                {
                    self.app.doc.lookup_item(r["item_id_1"])[2]
                    for r in self.rows
                    if self.app.doc.is_known_item(r["item_id_1"])
                }
            )
            base_cats = ["All Categories", "Smithing Materials", "Smithing Texts", "Usable Items", "Key Items", "Projectiles"]
            extra = [c for c in present_cats if c not in base_cats]
            self.cat_filter_combo["values"] = base_cats + extra
            self.slot_var.set("")
            self.id_var.set("")
            self.qty_var.set("")
            self.sel_info_var.set("Select an item on the left to edit, or tick checkboxes to batch-edit.")
        finally:
            self._pending_edit = False
            self._suspend_pending = False
        self.refresh_tree()

    def refresh_tree(self) -> None:
        self.tree.delete(*self.tree.get_children())
        q = self.filter_var.get().strip().lower()
        cat_sel = self.cat_filter_var.get()
        total_known = 0
        items_to_show: list[tuple[dict[str, Any], str, str, str]] = []
        for row in self.rows:
            if not self.app.doc.is_known_item(row["item_id_1"]):
                continue
            total_known += 1
            hex_id, name, cat = self.app.doc.lookup_item(row["item_id_1"])
            if cat_sel == "Smithing Texts":
                if not name.lower().startswith("smithing text"):
                    continue
            elif cat_sel != "All Categories" and cat != cat_sel:
                continue
            if q and q not in name.lower() and q not in hex_id.lower() and q not in cat.lower():
                continue
            items_to_show.append((row, hex_id, name, cat))

        key_funcs = {
            "slot": lambda x: x[0]["slot"],
            "id": lambda x: x[1],
            "name": lambda x: x[2].lower(),
            "type": lambda x: x[3].lower(),
            "quantity": lambda x: x[0]["quantity"],
        }
        items_to_show.sort(key=key_funcs.get(self._sort_col, key_funcs["slot"]), reverse=self._sort_desc)

        for idx, (row, hex_id, name, cat) in enumerate(items_to_show):
            chk = "☑" if row["slot"] in self.checked_slots else "☐"
            tag = "even" if idx % 2 == 0 else "odd"
            self.tree.insert(
                "",
                "end",
                iid=str(row["slot"]),
                values=(chk, row["slot"], hex_id, name, cat, row["quantity"]),
                tags=(tag,),
            )
        self._update_count_badge(len(items_to_show), total_known)

    def _sort_by(self, col: str) -> None:
        if self._sort_col == col:
            self._sort_desc = not self._sort_desc
        else:
            self._sort_col = col
            self._sort_desc = False
        self.refresh_tree()

    def _clear_all_checks(self) -> None:
        self.checked_slots.clear()
        for iid in self.tree.get_children():
            self.tree.set(iid, "check", "☐")
        self._update_count_badge()

    def _update_count_badge(self, shown: int | None = None, total_known: int | None = None) -> None:
        if shown is None:
            shown = len(self.tree.get_children())
        if total_known is None:
            total_known = sum(1 for r in self.rows if self.app.doc.is_known_item(r["item_id_1"]))
        checked = len(self.checked_slots)
        chk_part = f"  •  {checked} checked" if checked else ""
        self.count_var.set(f"{shown} shown / {total_known} items ({self.slot_count} slots){chk_part}")
        visible_ids = self.tree.get_children()
        all_checked = bool(visible_ids) and all(int(i) in self.checked_slots for i in visible_ids)
        self.tree.heading("check", text="☑" if all_checked else "☐")
        if checked:
            self.clear_checks_btn.pack(side="left", padx=(8, 0))
        else:
            self.clear_checks_btn.pack_forget()
        self._update_action_labels()

    def _update_action_labels(self) -> None:
        targets = self._target_slots()
        n = len(targets)
        if self.checked_slots and len(self.tree.selection()) <= 1:
            self.max_sel_btn.configure(text=f"Max Checked ({n})")
            self.delete_btn.configure(text=f"Delete Checked ({n})")
        elif n > 1:
            self.max_sel_btn.configure(text=f"Max Selected ({n})")
            self.delete_btn.configure(text=f"Delete Selected ({n})")
        else:
            self.max_sel_btn.configure(text="Max Selected (9999)")
            self.delete_btn.configure(text="Delete Item")

    def _on_double_click(self, event: tk.Event) -> None:
        if self.tree.identify_region(event.x, event.y) != "cell":
            return
        if self.tree.identify_column(event.x) == "#1":
            return
        if self.selected_slot is not None:
            self.qty_entry.focus_set()
            self.qty_entry.selection_range(0, tk.END)

    def _on_space_toggle(self, _event: tk.Event) -> str:
        focused = self.tree.focus()
        if focused:
            slot = int(focused)
            if slot in self.checked_slots:
                self.checked_slots.remove(slot)
                self.tree.set(focused, "check", "☐")
            else:
                self.checked_slots.add(slot)
                self.tree.set(focused, "check", "☑")
            self._update_count_badge()
        return "break"

    def _on_tree_click(self, event: tk.Event) -> str | None:
        # Let Ctrl+Click / Shift+Click pass through to Treeview's native multi-select
        if event.state & 0x5:
            return None
        region = self.tree.identify_region(event.x, event.y)
        col = self.tree.identify_column(event.x)
        if region == "heading" and col == "#1":
            visible_ids = self.tree.get_children()
            if not visible_ids:
                return "break"
            all_checked = all(int(i) in self.checked_slots for i in visible_ids)
            for iid in visible_ids:
                slot = int(iid)
                if all_checked:
                    self.checked_slots.discard(slot)
                    self.tree.set(iid, "check", "☐")
                else:
                    self.checked_slots.add(slot)
                    self.tree.set(iid, "check", "☑")
            self._update_count_badge()
            return "break"
        if region == "cell" and col == "#1":
            iid = self.tree.identify_row(event.y)
            if iid:
                slot = int(iid)
                if slot in self.checked_slots:
                    self.checked_slots.remove(slot)
                    self.tree.set(iid, "check", "☐")
                else:
                    self.checked_slots.add(slot)
                    self.tree.set(iid, "check", "☑")
                self._update_count_badge()
            return "break"
        return None

    def _clear_filter(self) -> None:
        self.filter_var.set("")
        self.cat_filter_var.set("All Categories")
        self.refresh_tree()

    def _on_select(self, _event: tk.Event) -> None:
        sel = self.tree.selection()
        if not sel:
            return
        self._suspend_pending = True
        try:
            slot = int(sel[0])
            self.selected_slot = slot
            row = self.rows[slot]
            hex_id, name, cat = self.app.doc.lookup_item(row["item_id_1"])
            self.slot_var.set(str(slot))
            self.id_var.set(hex_id)
            self.qty_var.set(str(row["quantity"]))
            if len(sel) > 1:
                self.sel_info_var.set(
                    f"{len(sel)} items selected  •  Click 'Max Selected' or 'Delete' to apply to all."
                )
            else:
                self.sel_info_var.set(f"{name}  [{cat}]  (File offset: {row['offset'] - PS4_PADDING:#x})")
            self._update_action_labels()
        finally:
            self._pending_edit = False
            self._suspend_pending = False

    def _apply_edit(self) -> None:
        if self.selected_slot is None:
            messagebox.showwarning("No Selection", "Select an item first.")
            return
        try:
            hex_swapped = swap_endian_hex(self.id_var.get())
            id1 = int(hex_swapped, 16)
            qty = int(self.qty_var.get().strip())
            if qty < 1 or qty > 0xFFFFFFFF:
                raise ValueError(f"Quantity must be between 1 and {0xFFFFFFFF} (use Delete Item to remove).")
        except ValueError as exc:
            messagebox.showerror("Invalid Input", f"Invalid item value: {exc}")
            return

        row = self.rows[self.selected_slot]
        id2 = row["item_id_2"] if id1 == row["item_id_1"] else id1
        self.app.doc.write_item_slot(self.start_offset, self.slot_size, self.selected_slot, id1, id2, qty)
        row["item_id_1"] = id1
        row["item_id_2"] = id2
        row["quantity"] = qty
        y_top = self.tree.yview()[0]
        self.refresh_tree()
        self.tree.yview_moveto(y_top)
        if str(self.selected_slot) in self.tree.get_children():
            self.tree.selection_set(str(self.selected_slot))
        self._pending_edit = False
        self.app.update_status(f"Updated {self.title_name} slot {self.selected_slot} (remember to Save).")

    def _target_slots(self) -> list[int]:
        """Return target slots from checkboxes and/or highlighted multi-selection."""
        sel = [int(s) for s in self.tree.selection()]
        if len(sel) > 1:
            return sorted(self.checked_slots.union(sel))
        if self.checked_slots:
            return sorted(self.checked_slots)
        return sel

    def _delete_selected(self) -> None:
        slots = self._target_slots()
        if not slots:
            messagebox.showwarning("No Selection", "Tick checkboxes or select one or more items first.")
            return
        prompt = (
            f"Clear {len(slots)} selected items in {self.title_name}?"
            if len(slots) > 1
            else f"Clear {self.title_name} slot {slots[0]}?"
        )
        if not messagebox.askyesno("Confirm Delete", prompt):
            return
        for slot in slots:
            self.app.doc.clear_item_slot(self.start_offset, self.slot_size, slot)
            self.rows[slot]["item_id_1"] = 0
            self.rows[slot]["item_id_2"] = 0
            self.rows[slot]["quantity"] = 0
            self.checked_slots.discard(slot)
        self._suspend_pending = True
        try:
            self.selected_slot = None
            self.slot_var.set("")
            self.id_var.set("")
            self.qty_var.set("")
            self.sel_info_var.set("Select an item on the left to edit, or tick checkboxes to batch-edit.")
        finally:
            self._pending_edit = False
            self._suspend_pending = False
        self.refresh_tree()
        self.app.update_status(f"Cleared {len(slots)} slot(s) in {self.title_name} (remember to Save).")

    def _max_selected(self) -> None:
        if not self.app.doc.data:
            messagebox.showwarning("No Save Loaded", "Open a save file first.")
            return
        slots = self._target_slots()
        if not slots:
            messagebox.showwarning(
                "No Selection",
                "Tick checkboxes beside items (or Ctrl+Click / Shift+Click) first.",
            )
            return
        updated = 0
        skipped_keys = 0
        for slot in slots:
            row = self.rows[slot]
            _hx, _name, cat = self.app.doc.lookup_item(row["item_id_1"])
            if cat == "Key Items":
                skipped_keys += 1
                continue
            self.app.doc.write_item_slot(
                self.start_offset,
                self.slot_size,
                slot,
                row["item_id_1"],
                row["item_id_2"],
                9999,
            )
            row["quantity"] = 9999
            updated += 1
        y_top = self.tree.yview()[0]
        self.refresh_tree()
        self.tree.yview_moveto(y_top)
        existing = set(self.tree.get_children())
        to_reselect = [str(s) for s in slots if str(s) in existing]
        if to_reselect and not self.checked_slots:
            self.tree.selection_set(to_reselect)
        skip_note = f" (skipped {skipped_keys} Key Item(s))" if skipped_keys else ""
        self.app.update_status(f"Maxed out {updated} selected item(s) in {self.title_name} to 9999{skip_note}.")

    def _max_all(self) -> None:
        if not self.app.doc.data:
            return
        cat_sel = self.cat_filter_var.get()
        if cat_sel == "Key Items" or cat_sel == "Smithing Texts":
            messagebox.showinfo("Skipped", "Key Items and Smithing Texts are not maxed to 9999.")
            return
        scope_label = (
            f"visible '{cat_sel}' items"
            if cat_sel != "All Categories"
            else "non-Key items"
        )
        if not messagebox.askyesno(
            "Max Out Items",
            f"Set quantity to 9999 for all {scope_label} in {self.title_name}?",
        ):
            return
        visible_iids = {int(iid) for iid in self.tree.get_children()} if cat_sel != "All Categories" else None
        count = 0
        for row in self.rows:
            if not self.app.doc.is_known_item(row["item_id_1"]):
                continue
            if visible_iids is not None and row["slot"] not in visible_iids:
                continue
            _hx, _name, cat = self.app.doc.lookup_item(row["item_id_1"])
            if cat == "Key Items":
                continue
            self.app.doc.write_item_slot(
                self.start_offset,
                self.slot_size,
                row["slot"],
                row["item_id_1"],
                row["item_id_2"],
                9999,
            )
            row["quantity"] = 9999
            count += 1
        self.refresh_tree()
        if count == 0:
            self.app.update_status(f"No eligible items found to max in {self.title_name}.")
        else:
            self.app.update_status(f"Maxed out {count} item(s) in {self.title_name} to 9999.")

    def _open_add_modal(self) -> None:
        if not self.app.doc.data:
            messagebox.showwarning("No Save Loaded", "Open a save file first.")
            return
        AddPickerModal(
            self,
            title=f"Add Item to {self.title_name}",
            categories=[
                "All Items & Mats",
                "Smithing Materials",
                "Smithing Texts",
                "Usable Items",
                "Key Items",
                "Projectiles",
            ],
            items_provider=self.app.doc.filtered_consumable_dropdown,
            mode="item",
            on_add=self._add_item_from_modal,
        )

    def _add_item_from_modal(
        self, chosen: str | list[str], qty: int, rarity: int, modal: tk.Toplevel
    ) -> tuple[bool, str]:
        if isinstance(chosen, list):
            return self._add_items_batch(chosen, qty, rarity, modal)
        item_hex = chosen.split(" - ", 1)[0].strip().upper()
        info = self.app.doc.items_db.get(item_hex, {})
        item_name = info.get("name", chosen.split(" - ", 1)[1])
        item_type = info.get("type", "")
        if self.app.doc.is_gear_type(item_type):
            messagebox.showinfo(
                "Use Gear Tabs",
                f"{item_name} is {item_type}. Add gear on the Weapons, Armor, or Accessories & Cores tab.",
                parent=modal,
            )
            return False, ""
        is_smithing_text = item_name.lower().startswith("smithing text")
        qty = 1 if is_smithing_text else max(1, min(0xFFFFFFFF, qty))
        rarity = 3 if is_smithing_text else max(0, min(5, rarity))
        id1 = int(swap_endian_hex(item_hex), 16)

        existing = next((r for r in self.rows if r["item_id_1"] == id1), None)
        if existing is not None:
            if is_smithing_text or item_type == "Key Items":
                messagebox.showinfo(
                    "Already Present",
                    f"{item_name} is already in {self.title_name} slot {existing['slot']}.",
                    parent=modal,
                )
                return False, ""
            new_qty = min(0xFFFFFFFF, existing["quantity"] + qty)
            if not messagebox.askyesno(
                "Merge Existing Stack?",
                f"{item_name} already exists in {self.title_name} slot {existing['slot']} (Qty {existing['quantity']}).\n\n"
                f"Increase its quantity to {new_qty}?",
                parent=modal,
            ):
                return False, ""
            self.app.doc.write_item_slot(
                self.start_offset,
                self.slot_size,
                existing["slot"],
                existing["item_id_1"],
                existing["item_id_2"],
                new_qty,
            )
            existing["quantity"] = new_qty
            self.refresh_tree()
            if str(existing["slot"]) in self.tree.get_children():
                self.tree.selection_set(str(existing["slot"]))
                self.tree.see(str(existing["slot"]))
            msg = f"Updated {item_name} in {self.title_name} slot {existing['slot']} -> x{new_qty}."
            self.app.update_status(msg)
            return True, msg

        empty_row = next((r for r in self.rows if r["item_id_1"] == 0), None)
        if empty_row is None:
            messagebox.showerror("Full", f"No empty slots remaining in {self.title_name}.", parent=modal)
            return False, ""
        slot = empty_row["slot"]
        self.app.doc.init_item_slot(
            self.start_offset,
            self.slot_size,
            slot,
            id1,
            qty,
            rarity=rarity,
            is_smithing_text=is_smithing_text,
        )
        empty_row["item_id_1"] = id1
        empty_row["item_id_2"] = id1
        empty_row["quantity"] = qty
        self.refresh_tree()
        if str(slot) in self.tree.get_children():
            self.tree.selection_set(str(slot))
            self.tree.see(str(slot))
        msg = f"Added {item_name} x{qty} to {self.title_name} slot {slot}."
        self.app.update_status(msg)
        return True, msg

    def _add_items_batch(
        self, chosen_list: list[str], qty: int, rarity: int, modal: tk.Toplevel
    ) -> tuple[bool, str]:
        added = 0
        merged = 0
        skipped = 0
        last_slot: int | None = None
        full = False
        existing_by_id = {r["item_id_1"]: r for r in self.rows if r["item_id_1"] != 0}
        empty_iter = (r for r in self.rows if r["item_id_1"] == 0)

        for chosen in chosen_list:
            item_hex = chosen.split(" - ", 1)[0].strip().upper()
            info = self.app.doc.items_db.get(item_hex, {})
            item_name = info.get("name", chosen.split(" - ", 1)[1])
            item_type = info.get("type", "")
            if self.app.doc.is_gear_type(item_type):
                skipped += 1
                continue
            is_smithing_text = item_name.lower().startswith("smithing text")
            use_qty = 1 if is_smithing_text else max(1, min(0xFFFFFFFF, qty))
            use_rarity = 3 if is_smithing_text else max(0, min(5, rarity))
            id1 = int(swap_endian_hex(item_hex), 16)

            existing = existing_by_id.get(id1)
            if existing is not None:
                if is_smithing_text or item_type == "Key Items":
                    skipped += 1
                    continue
                new_qty = min(0xFFFFFFFF, existing["quantity"] + use_qty)
                self.app.doc.write_item_slot(
                    self.start_offset,
                    self.slot_size,
                    existing["slot"],
                    existing["item_id_1"],
                    existing["item_id_2"],
                    new_qty,
                )
                existing["quantity"] = new_qty
                merged += 1
                last_slot = existing["slot"]
                continue

            empty_row = next(empty_iter, None)
            if empty_row is None:
                full = True
                break
            slot = empty_row["slot"]
            self.app.doc.init_item_slot(
                self.start_offset,
                self.slot_size,
                slot,
                id1,
                use_qty,
                rarity=use_rarity,
                is_smithing_text=is_smithing_text,
            )
            empty_row["item_id_1"] = id1
            empty_row["item_id_2"] = id1
            empty_row["quantity"] = use_qty
            existing_by_id[id1] = empty_row
            added += 1
            last_slot = slot

        if added or merged:
            self.refresh_tree()
            if last_slot is not None and str(last_slot) in self.tree.get_children():
                self.tree.selection_set(str(last_slot))
                self.tree.see(str(last_slot))

        parts = [f"Added {added}"]
        if merged:
            parts.append(f"merged {merged}")
        if skipped:
            parts.append(f"skipped {skipped}")
        msg = f"{', '.join(parts)} item(s) in {self.title_name}."
        if full:
            msg += " (Stopped: no empty slots left.)"
            messagebox.showwarning("Full", msg, parent=modal)
            if added == 0 and merged == 0:
                return False, ""
        elif added == 0 and merged == 0:
            messagebox.showinfo("Nothing Added", f"All {skipped} selected item(s) were already present or skipped.", parent=modal)
            return False, ""
        self.app.update_status(msg)
        return True, msg


class GearTab(ttk.Frame):
    """Reusable tab for Carried Gear (144B x 700) and Storehouse Gear (136B x 4000)."""

    def __init__(
        self,
        parent: ttk.Notebook,
        app: "Nioh2ModernApp",
        title: str,
        allowed_types: list[str],
        add_categories: list[str],
        show_yokai_gauge: bool = False,
        show_fam: bool = True,
        show_category_col: bool = False,
        show_rarity: bool = True,
        start_offset: int = WEAPON_START,
        slot_size: int = WEAPON_SIZE,
        slot_count: int = WEAPON_SLOTS,
        backing_attr: str = "weapons",
    ) -> None:
        super().__init__(parent, style="Bg.TFrame")
        self.app = app
        self.title_name = title
        self.allowed_types = set(allowed_types)
        self.add_categories = add_categories
        self.show_yokai_gauge = show_yokai_gauge
        self.show_fam = show_fam
        self.show_category_col = show_category_col
        self.show_rarity = show_rarity
        self.start_offset = start_offset
        self.slot_size = slot_size
        self.slot_count = slot_count
        self.backing_attr = backing_attr

        self.selected_slot: int | None = None
        self._pending_edit: bool = False
        self._suspend_pending: bool = False
        self.current_effect_scope: str = title if title in EFFECT_EXCLUDE_RULES else "All Effects"
        self.filter_var = tk.StringVar()
        self.cat_filter_var = tk.StringVar(value="All Categories")
        self._sort_col = "slot"
        self._sort_desc = False
        self._build_ui()

    def _gear_list(self) -> list[dict[str, Any]]:
        return getattr(self.app, self.backing_attr)

    def _build_ui(self) -> None:
        bar = ttk.Frame(self, style="Surface.TFrame", padding=(12, 10))
        bar.pack(fill="x", padx=12, pady=(12, 8))

        ttk.Label(bar, text="Search:", style="SurfaceMuted.TLabel").pack(side="left", padx=(0, 6))
        self.search_entry = ttk.Entry(bar, textvariable=self.filter_var, width=24, style="Modern.TEntry")
        self.search_entry.pack(side="left", padx=(0, 4))
        self.search_entry.bind("<KeyRelease>", lambda e: schedule_debounce(self, "_search_job", self.refresh_tree, e))
        ttk.Button(
            bar,
            text="×",
            style="Ghost.TButton",
            width=2,
            command=lambda: (self.filter_var.set(""), self.refresh_tree()),
        ).pack(side="left", padx=(0, 8))

        if self.show_category_col:
            ttk.Label(bar, text="Filter:", style="SurfaceMuted.TLabel").pack(side="left", padx=(0, 6))
            self.cat_filter_combo = ttk.Combobox(
                bar,
                textvariable=self.cat_filter_var,
                state="readonly",
                values=["All Categories"] + sorted(self.allowed_types),
                width=20,
            )
            self.cat_filter_combo.pack(side="left", padx=(0, 6))
            self.cat_filter_combo.bind("<<ComboboxSelected>>", lambda _e: self.refresh_tree())

        ttk.Button(
            bar,
            text="Clear",
            style="Ghost.TButton",
            command=self._clear_filter,
        ).pack(side="left", padx=(0, 12))

        self.count_var = tk.StringVar(value="0 items")
        ttk.Label(bar, textvariable=self.count_var, style="Badge.TLabel").pack(side="left")

        ttk.Button(
            bar,
            text=f"+ Add {self.title_name}...",
            style="Accent.TButton",
            command=self._open_add_modal,
        ).pack(side="right")

        body = ttk.Frame(self, style="Bg.TFrame")
        body.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        body.columnconfigure(0, weight=3)
        body.columnconfigure(1, weight=2)
        body.rowconfigure(0, weight=1)

        left = ttk.Frame(body, style="Card.TFrame", padding=10)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        left.rowconfigure(0, weight=1)
        left.columnconfigure(0, weight=1)

        col_defs: list[tuple[str, str, int]] = [
            ("slot", "Slot", 48),
            ("id", "ID", 62),
            ("name", "Name", 220),
        ]
        if self.show_category_col:
            col_defs.append(("type", "Category", 130))
        col_defs.extend([("level", "Lv", 48), ("higher_mod", "+Val", 50)])
        if self.show_rarity:
            col_defs.append(("tier", "Rarity", 52))
        if self.show_fam:
            col_defs.append(("fam", "Fam", 68))

        self.tree = ttk.Treeview(
            left,
            columns=[c[0] for c in col_defs],
            show="headings",
            style="Modern.Treeview",
        )
        for col, title, w in col_defs:
            self.tree.heading(col, text=title, command=lambda c=col: self._sort_by(c))
            self.tree.column(col, width=w, anchor="w" if col in ("name", "type") else "center")
        self.tree.tag_configure("even", background=COLORS["input"])
        self.tree.tag_configure("odd", background=COLORS["row_alt"])
        for r_idx, r_col in RARITY_COLORS.items():
            self.tree.tag_configure(f"rarity_{r_idx}", foreground=r_col)
        vsb = ttk.Scrollbar(left, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        self.tree.bind("<<TreeviewSelect>>", self._on_select)

        right_outer = ttk.Frame(body, style="Card.TFrame")
        right_outer.grid(row=0, column=1, sticky="nsew")
        right = self.app._make_scrollable_panel(right_outer)
        ttk.Label(right, text=f"{self.title_name} Editor", style="CardTitle.TLabel").pack(anchor="w", pady=(0, 8))

        props = ttk.Frame(right, style="Card.TFrame")
        props.pack(fill="x")
        self.vars: dict[str, tk.StringVar] = {}
        fields: list[tuple[str, str]] = [
            ("item_id_1", "Item ID (Hex)"),
            ("level", "Level"),
            ("level_start", "Base Level"),
            ("higher_mod", "+ Value"),
        ]
        if self.show_rarity:
            fields.append(("tier", "Rarity (0-5)"))
        if self.show_fam:
            fields.append(("fam", "Familiarity"))
        if self.show_yokai_gauge:
            fields.append(("yokai_gauge", "Yokai Gauge"))
        fields.append(("attempts", "Attempts"))

        for idx, (key, label) in enumerate(fields):
            r, c = divmod(idx, 2)
            ttk.Label(props, text=label, style="Field.TLabel").grid(row=r, column=c * 2, sticky="w", padx=(0, 6), pady=4)
            var = tk.StringVar()
            self.vars[key] = var
            ttk.Entry(props, textvariable=var, width=12, style="Modern.TEntry").grid(
                row=r, column=c * 2 + 1, sticky="ew", padx=(0, 12), pady=4
            )
        props.columnconfigure(1, weight=1)
        props.columnconfigure(3, weight=1)

        ttk.Label(right, text="Effects (#1 Locked Header, #2-#7 Editable)", style="CardTitle.TLabel").pack(
            anchor="w", pady=(12, 6)
        )
        eff_frame = ttk.Frame(right, style="Card.TFrame")
        eff_frame.pack(fill="x")
        self.eff_combos: list[SearchableCombo] = []
        self.eff_mags: list[tk.StringVar] = []
        self.app._build_effect_rows(
            eff_frame,
            self.eff_combos,
            self.eff_mags,
            lock_first=True,
            effect_scope=lambda: self.current_effect_scope,
        )
        for var in self.vars.values():
            var.trace_add("write", self._mark_pending)
        for i in range(1, 7):
            self.eff_combos[i]._cb_var.trace_add("write", self._mark_pending)
            self.eff_mags[i].trace_add("write", self._mark_pending)
        ttk.Label(
            right,
            text="Value guide: %/decimal caps use x10 (80 = 8.0%)  •  Grades: 0=D-, 6=B-, 11=A+, 14=AA+  •  Integers: 1:1",
            style="Muted.TLabel",
            wraplength=420,
        ).pack(anchor="w", pady=(6, 0))

        btns = ttk.Frame(right, style="Card.TFrame")
        btns.pack(fill="x", pady=(14, 0))
        ttk.Button(btns, text="Apply Changes", style="Accent.TButton", command=self._apply).pack(side="left", padx=(0, 8))
        ttk.Button(btns, text="Delete Item", style="Danger.TButton", command=self._delete).pack(side="left")

    def _clear_filter(self) -> None:
        self.filter_var.set("")
        self.cat_filter_var.set("All Categories")
        self.refresh_tree()

    def _mark_pending(self, *_args: Any) -> None:
        if not self._suspend_pending and self.selected_slot is not None:
            self._pending_edit = True

    def _clear_editor_fields(self) -> None:
        self._suspend_pending = True
        try:
            self.selected_slot = None
            for var in self.vars.values():
                var.set("")
            for cb, mv in zip(self.eff_combos, self.eff_mags):
                cb.set("")
                mv.set("")
        finally:
            self._pending_edit = False
            self._suspend_pending = False

    def reload(self) -> None:
        self.filter_var.set("")
        self.cat_filter_var.set("All Categories")
        self._clear_editor_fields()
        self.refresh_tree()

    def _sort_by(self, col: str) -> None:
        if self._sort_col == col:
            self._sort_desc = not self._sort_desc
        else:
            self._sort_col = col
            self._sort_desc = False
        self.refresh_tree()

    def refresh_tree(self) -> None:
        self.tree.delete(*self.tree.get_children())
        q = self.filter_var.get().strip().lower()
        cat_sel = self.cat_filter_var.get()
        rows: list[tuple[dict[str, Any], str, str, str]] = []
        total_cat = 0
        for w in self._gear_list():
            if not self.app.doc.is_known_item(w["item_id_1"]):
                continue
            hx, name, cat = self.app.doc.lookup_item(w["item_id_1"])
            if cat not in self.allowed_types:
                continue
            total_cat += 1
            if cat_sel != "All Categories" and cat != cat_sel:
                continue
            if q and q not in name.lower() and q not in hx.lower() and q not in cat.lower():
                continue
            rows.append((w, hx, name, cat))

        key_funcs = {
            "slot": lambda x: x[0]["slot"],
            "id": lambda x: x[1],
            "name": lambda x: x[2].lower(),
            "type": lambda x: x[3].lower(),
            "level": lambda x: x[0]["level"],
            "higher_mod": lambda x: x[0]["higher_mod"],
            "tier": lambda x: x[0]["tier"],
            "fam": lambda x: x[0]["fam"],
        }
        rows.sort(key=key_funcs.get(self._sort_col, key_funcs["slot"]), reverse=self._sort_desc)
        for idx, (w, hx, name, cat) in enumerate(rows):
            vals: list[Any] = [w["slot"], hx, name]
            if self.show_category_col:
                vals.append(cat)
            vals.extend([w["level"], w["higher_mod"]])
            if self.show_rarity:
                vals.append(w["tier"])
            if self.show_fam:
                vals.append(w["fam"])
            tag = "even" if idx % 2 == 0 else "odd"
            if self.show_rarity:
                r_tag = f"rarity_{max(0, min(5, int(w['tier'])))}"
                self.tree.insert("", "end", iid=str(w["slot"]), values=vals, tags=(tag, r_tag))
            else:
                self.tree.insert("", "end", iid=str(w["slot"]), values=vals, tags=(tag,))
        self.count_var.set(f"{len(rows)} shown / {total_cat} items ({self.slot_count} slots)")

    def _on_select(self, _ev: tk.Event) -> None:
        sel = self.tree.selection()
        if not sel:
            return
        slot = int(sel[0])
        self._suspend_pending = True
        try:
            self.selected_slot = slot
            w = self._gear_list()[slot]
            if self.title_name == "Storehouse Gear":
                _, _, cat = self.app.doc.lookup_item(w["item_id_1"])
                if cat == "Weapon":
                    scope = "Weapons"
                elif cat.startswith("Armor"):
                    scope = "Armor"
                elif cat == "Accessory":
                    scope = "Accessories"
                elif cat == "Soul Core":
                    scope = "Soul Cores"
                else:
                    scope = "All Effects"
                if scope != self.current_effect_scope:
                    self.current_effect_scope = scope
                    scoped_vals = filter_effects_for_scope(self.app.doc.effect_dropdown, scope)
                    for cb in self.eff_combos[1:]:
                        cb.set_all_values(scoped_vals)
            for k, var in self.vars.items():
                if k == "item_id_1":
                    var.set(swap_endian_hex(f"{w[k]:04X}"))
                else:
                    var.set(str(w[k]))
            for i in range(7):
                eff = w["effects"][i]
                if i == 0:
                    if eff["id"] == 0xFFFFFFFF:
                        self.eff_combos[i].set("FFFFFFFF - Empty (Locked)")
                    else:
                        self.eff_combos[i].set(f"0x{eff['id']:08X} (Locked Header)")
                elif eff["id"] == 0xFFFFFFFF:
                    self.eff_combos[i].set("FFFFFFFF - Empty")
                else:
                    hx = f"{eff['id']:08X}"[-4:]
                    match = self.app.doc.effect_dropdown_by_id.get(hx, "")
                    self.eff_combos[i].set(match or f"{eff['id']:08X}")
                self.eff_mags[i].set(str(eff["mag"]))
        finally:
            self._pending_edit = False
            self._suspend_pending = False

    def _apply(self) -> None:
        if self.selected_slot is None:
            return
        gear_list = self._gear_list()
        w = gear_list[self.selected_slot]
        updated = dict(w)
        updated["effects"] = [dict(e) for e in w["effects"]]
        bounds = {
            "item_id_1": 0xFFFF,
            "level": 0xFFFF,
            "level_start": 0xFFFF,
            "higher_mod": 0xFFFF,
            "tier": 0xFF,
            "fam": 0xFFFFFFFF,
            "yokai_gauge": 0xFFFF,
            "attempts": 0xFFFF,
        }
        try:
            for k, var in self.vars.items():
                if k == "item_id_1":
                    val = int(swap_endian_hex(var.get()), 16)
                    updated["item_id_1"] = val
                    if val != w["item_id_1"]:
                        updated["item_id_2"] = val
                else:
                    val = int(var.get().strip())
                    if val < 0 or val > bounds[k]:
                        raise ValueError(f"{k} must be between 0 and {bounds[k]}")
                    updated[k] = val
            # Slot #1 (index 0) is locked; preserve it untouched and apply #2..#7
            for i in range(1, 7):
                chosen = self.eff_combos[i].get().strip()
                hex_part = chosen.split(" - ", 1)[0].strip().upper()
                if not hex_part or hex_part in ("FFFF", "FFFFFFFF"):
                    updated["effects"][i]["id"] = 0xFFFFFFFF
                    updated["effects"][i]["mag"] = 0
                    updated["effects"][i]["f1"] = 0
                    updated["effects"][i]["f2"] = 0
                else:
                    eid = int(hex_part, 16)
                    if eid < 0 or eid > 0xFFFFFFFF:
                        raise ValueError(f"Effect #{i+1} ID out of range")
                    mag = int(self.eff_mags[i].get().strip() or "0")
                    if mag < 0 or mag > 0xFFFFFFFF:
                        raise ValueError(f"Effect #{i+1} magnitude must be 0..{0xFFFFFFFF}")
                    updated["effects"][i]["id"] = eid
                    updated["effects"][i]["mag"] = mag
                    if updated["effects"][i]["f1"] == 0 and updated["effects"][i]["f2"] == 0:
                        updated["effects"][i]["f1"] = 8000
                        updated["effects"][i]["f2"] = 2
            imbue_slots = validate_no_duplicate_effects(self.app.doc.effects_by_id, updated["effects"], start_idx=1)
            if len(imbue_slots) > 1:
                summary = ", ".join(f"#{s}: {n}" for s, n in imbue_slots)
                if not messagebox.askyesno(
                    "Multiple Imbue Effects",
                    f"Multiple Imbue effects selected ({summary}).\n\n"
                    "Nioh 2 weapons normally only allow one Imbue element and may re-roll conflicting slots.\nApply anyway?",
                ):
                    return
            self.app.doc.write_gear_slot(updated, self.start_offset, self.slot_size)
        except ValueError as exc:
            messagebox.showerror("Invalid Input", f"Invalid value: {exc}")
            return
        gear_list[self.selected_slot] = updated
        self.app.refresh_gear_tabs(self.backing_attr)
        if str(updated["slot"]) in self.tree.get_children():
            self.tree.selection_set(str(updated["slot"]))
            self._pending_edit = False
        else:
            self._clear_editor_fields()
        self.app.update_status(f"Updated {self.title_name} slot {updated['slot']} (remember to Save).")

    def _delete(self) -> None:
        if self.selected_slot is None:
            return
        if not messagebox.askyesno("Confirm", f"Delete {self.title_name} slot {self.selected_slot}?"):
            return
        slot = self.selected_slot
        gear_list = self._gear_list()
        self.app.doc.clear_gear_slot(slot, self.start_offset, self.slot_size)
        gear_list[slot]["item_id_1"] = 0
        gear_list[slot]["item_id_2"] = 0
        gear_list[slot]["quantity"] = 0
        self._clear_editor_fields()
        self.refresh_tree()
        self.app.update_status(f"Deleted {self.title_name} slot {slot} cleanly (remember to Save).")

    def _open_add_modal(self) -> None:
        if not self.app.doc.data:
            messagebox.showwarning("No Save Loaded", "Open a save file first.")
            return
        AddPickerModal(
            self,
            title=f"Add {self.title_name}",
            categories=self.add_categories,
            items_provider=self.app.doc.filtered_gear_dropdown,
            mode="gear",
            on_add=self._add_from_modal,
            show_rarity=self.show_rarity,
        )

    def _add_from_modal(
        self, chosen: str | list[str], level: int, rarity: int, modal: tk.Toplevel
    ) -> tuple[bool, str]:
        if isinstance(chosen, list):
            return self._add_gear_batch(chosen, level, rarity, modal)
        item_hex = chosen.split(" - ", 1)[0].strip().upper()
        info = self.app.doc.items_db.get(item_hex, {})
        item_name = info.get("name", chosen.split(" - ", 1)[1])
        item_type = info.get("type", "")
        if item_type not in self.allowed_types:
            messagebox.showerror("Invalid Type", f"{item_name} ({item_type}) belongs on another tab.", parent=modal)
            return False, ""
        level = max(1, min(65535, level))
        rarity = max(0, min(5, rarity))
        gear_list = self._gear_list()
        empty_slot = next((w["slot"] for w in gear_list if w["item_id_1"] == 0), None)
        if empty_slot is None:
            messagebox.showerror("Full", f"No empty slots remaining in {self.title_name} ({self.slot_count} slots).", parent=modal)
            return False, ""
        id1 = int(swap_endian_hex(item_hex), 16)
        created = self.app.doc.init_gear_slot(
            empty_slot,
            id1,
            level,
            rarity,
            item_type,
            start=self.start_offset,
            size=self.slot_size,
        )
        gear_list[empty_slot] = created
        self.refresh_tree()
        if str(empty_slot) in self.tree.get_children():
            self.tree.selection_set(str(empty_slot))
            self.tree.see(str(empty_slot))
        msg = f"Added {item_name} (Lv {level}, Rarity {rarity}) to {self.title_name} slot {empty_slot}."
        self.app.update_status(msg)
        return True, msg

    def _add_gear_batch(
        self, chosen_list: list[str], level: int, rarity: int, modal: tk.Toplevel
    ) -> tuple[bool, str]:
        level = max(1, min(65535, level))
        rarity = max(0, min(5, rarity))
        gear_list = self._gear_list()
        empty_iter = (w["slot"] for w in gear_list if w["item_id_1"] == 0)
        added = 0
        skipped = 0
        last_slot: int | None = None
        full = False

        for chosen in chosen_list:
            item_hex = chosen.split(" - ", 1)[0].strip().upper()
            info = self.app.doc.items_db.get(item_hex, {})
            item_type = info.get("type", "")
            if item_type not in self.allowed_types:
                skipped += 1
                continue
            empty_slot = next(empty_iter, None)
            if empty_slot is None:
                full = True
                break
            id1 = int(swap_endian_hex(item_hex), 16)
            created = self.app.doc.init_gear_slot(
                empty_slot,
                id1,
                level,
                rarity,
                item_type,
                start=self.start_offset,
                size=self.slot_size,
            )
            gear_list[empty_slot] = created
            added += 1
            last_slot = empty_slot

        if added:
            self.refresh_tree()
            if last_slot is not None and str(last_slot) in self.tree.get_children():
                self.tree.selection_set(str(last_slot))
                self.tree.see(str(last_slot))

        msg = f"Added {added} gear item(s) (Lv {level}, Rarity {rarity}) to {self.title_name}" + (f" (skipped {skipped})." if skipped else ".")
        if full:
            msg += " (Stopped: no empty slots left.)"
            messagebox.showwarning("Full", msg, parent=modal)
            if added == 0:
                return False, ""
        elif added == 0:
            messagebox.showinfo("Nothing Added", f"All {skipped} selected entry/entries belong on another tab.", parent=modal)
            return False, ""
        self.app.update_status(msg)
        return True, msg


class Nioh2ModernApp:
    """Main Tkinter application window."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Nioh 2 Save Editor")
        self.root.geometry("1260x780")
        self.root.minsize(1040, 660)
        self.root.configure(bg=COLORS["bg"])

        self.base_dir = Path(__file__).resolve().parent
        self.doc = SaveDocument(self.base_dir)
        self.weapons: list[dict[str, Any]] = []
        self.storehouse_gear: list[dict[str, Any]] = []
        self.scrolls: list[dict[str, Any]] = []
        self.selected_scroll_slot: int | None = None
        self._pending_skills_edit: bool = False
        self._pending_stats_edit: bool = False
        self._suspend_stats_trace: bool = False
        self._pending_scroll_edit: bool = False
        self._suspend_scroll_trace: bool = False

        self._configure_styles()
        self._build_header()
        self._build_tabs()
        self._build_statusbar()
        self._build_empty_overlay()
        self._bind_shortcuts()
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _make_scrollable_panel(self, parent: ttk.Frame) -> ttk.Frame:
        """Create a vertically scrollable Card.TFrame inside parent."""
        canvas = tk.Canvas(parent, bg=COLORS["card"], highlightthickness=0, bd=0)
        vsb = ttk.Scrollbar(parent, orient="vertical", command=canvas.yview)
        inner = ttk.Frame(canvas, style="Card.TFrame", padding=14)
        win_id = canvas.create_window((0, 0), window=inner, anchor="nw")
        canvas.configure(yscrollcommand=vsb.set)
        inner.bind("<Configure>", lambda _e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda e: canvas.itemconfigure(win_id, width=e.width))

        def _on_mousewheel(event: tk.Event) -> None:
            if event.delta:
                canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        def _bind_wheel(_e: tk.Event) -> None:
            canvas.bind_all("<MouseWheel>", _on_mousewheel)
            canvas.bind_all("<Prior>", lambda _ev: canvas.yview_scroll(-1, "pages"))
            canvas.bind_all("<Next>", lambda _ev: canvas.yview_scroll(1, "pages"))

        def _unbind_wheel(_e: tk.Event) -> None:
            canvas.unbind_all("<MouseWheel>")
            canvas.unbind_all("<Prior>")
            canvas.unbind_all("<Next>")

        inner.bind("<Enter>", _bind_wheel)
        inner.bind("<Leave>", _unbind_wheel)
        canvas.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        parent.rowconfigure(0, weight=1)
        parent.columnconfigure(0, weight=1)
        return inner

    def _build_empty_overlay(self) -> None:
        self.empty_overlay = ttk.Frame(self.root, style="Bg.TFrame")
        self.empty_overlay.place(in_=self.workspace_frame, relx=0, rely=0, relwidth=1, relheight=1)

        card = ttk.Frame(self.empty_overlay, style="Card.TFrame", padding=32)
        card.place(relx=0.5, rely=0.45, anchor="center")
        ttk.Label(card, text="No Save File Loaded", style="CardTitle.TLabel", font=("Segoe UI Semibold", 14)).pack(
            pady=(0, 8)
        )
        ttk.Label(
            card,
            text="Open a decrypted PS4 (APP.BIN) or PC (SAVEDATA.BIN) save to edit\n"
            "Storehouse, Inventory, Weapons, Armor, Accessories & Cores, Scrolls, Stats, and Skill Points.",
            style="Muted.TLabel",
            justify="center",
        ).pack(pady=(0, 18))
        ttk.Button(
            card,
            text="Open Save File...  (Ctrl+O)",
            style="Accent.TButton",
            command=self._open_dialog,
        ).pack()

    def _bind_shortcuts(self) -> None:
        self.root.bind_all("<Control-o>", lambda _e: self._open_dialog())
        self.root.bind_all("<Control-O>", lambda _e: self._open_dialog())
        self.root.bind_all("<Control-s>", lambda _e: self._save_current())
        self.root.bind_all("<Control-S>", lambda _e: self._save_current())
        self.root.bind_all("<Control-Shift-S>", lambda _e: self._save_as())
        self.root.bind_all("<Control-Shift-s>", lambda _e: self._save_as())
        self.root.bind_all("<Control-f>", lambda _e: self._focus_search())
        self.root.bind_all("<Control-F>", lambda _e: self._focus_search())

    def _focus_search(self) -> None:
        if not self.doc.data:
            return
        target_map = {
            "storehouse": self.storehouse_tab.search_entry,
            "storehouse_gear": self.storehouse_gear_tab.search_entry,
            "inventory": self.inventory_tab.search_entry,
            "weapons": self.weapons_tab.search_entry,
            "armor": self.armor_tab.search_entry,
            "accessories": self.accessories_tab.search_entry,
            "soul_cores": self.soul_cores_tab.search_entry,
            "scrolls": self.scroll_search_entry,
        }
        target = target_map.get(self._active_page)
        if target is not None:
            target.focus_set()
            target.select_range(0, tk.END)

    def _pending_edit_entries(self) -> list[tuple[str, Any, Any]]:
        """Return [(label, apply_fn, is_pending_fn)] for tabs with unapplied edits."""
        tabs: list[tuple[str, Any, Any]] = [
            ("Inventory", self.inventory_tab._apply_edit, lambda: self.inventory_tab._pending_edit),
            ("Storehouse", self.storehouse_tab._apply_edit, lambda: self.storehouse_tab._pending_edit),
            ("Weapons", self.weapons_tab._apply, lambda: self.weapons_tab._pending_edit),
            ("Armor", self.armor_tab._apply, lambda: self.armor_tab._pending_edit),
            ("Accessories", self.accessories_tab._apply, lambda: self.accessories_tab._pending_edit),
            ("Soul Cores", self.soul_cores_tab._apply, lambda: self.soul_cores_tab._pending_edit),
            ("Storehouse Gear", self.storehouse_gear_tab._apply, lambda: self.storehouse_gear_tab._pending_edit),
            ("Scrolls", self._apply_scroll, lambda: self._pending_scroll_edit),
            ("Character Stats", self._apply_stats, lambda: self._pending_stats_edit),
            ("Skill Points", self._apply_skills, lambda: self._pending_skills_edit),
        ]
        return [(lbl, fn, chk) for lbl, fn, chk in tabs if chk()]

    def _has_any_pending_edits(self) -> bool:
        return bool(self._pending_edit_entries())

    def _check_pending_edits_before_save(self) -> bool:
        pending = self._pending_edit_entries()
        if not pending:
            return True
        names = ", ".join(lbl for lbl, _, _ in pending)
        ans = messagebox.askyesnocancel(
            "Unapplied Changes",
            f"You have unapplied changes in: {names}.\n\n"
            "Apply them before saving?",
        )
        if ans is None:
            return False
        if ans is True:
            for _lbl, fn, chk in pending:
                fn()
                if chk():
                    return False
        return True

    def _confirm_discard_if_dirty(self) -> bool:
        if not self.doc.dirty and not self._has_any_pending_edits():
            return True
        ans = messagebox.askyesnocancel(
            "Unsaved Changes",
            "You have unsaved changes. Save before continuing?",
        )
        if ans is None:
            return False
        if ans is True:
            self._save_current()
            return not self.doc.dirty and not self._has_any_pending_edits()
        return True

    def _on_close(self) -> None:
        if self._confirm_discard_if_dirty():
            self.root.destroy()

    def _configure_styles(self) -> None:
        self.root.option_add("*TCombobox*Listbox.background", COLORS["input"])
        self.root.option_add("*TCombobox*Listbox.foreground", COLORS["text"])
        self.root.option_add("*TCombobox*Listbox.selectBackground", COLORS["selection"])
        self.root.option_add("*TCombobox*Listbox.selectForeground", "#ffffff")
        self.root.option_add("*Listbox.background", COLORS["input"])
        self.root.option_add("*Listbox.foreground", COLORS["text"])
        self.root.option_add("*Listbox.selectBackground", COLORS["selection"])
        self.root.option_add("*Listbox.selectForeground", "#ffffff")

        style = ttk.Style(self.root)
        style.theme_use("clam")

        style.configure("Bg.TFrame", background=COLORS["bg"])
        style.configure("Surface.TFrame", background=COLORS["surface"])
        style.configure("Card.TFrame", background=COLORS["card"], relief="flat")

        style.configure("TLabel", background=COLORS["bg"], foreground=COLORS["text"], font=("Segoe UI", 10))
        style.configure("Header.TLabel", background=COLORS["surface"], foreground=COLORS["text"], font=("Segoe UI Semibold", 15))
        style.configure("SubHeader.TLabel", background=COLORS["surface"], foreground=COLORS["muted"], font=("Segoe UI", 9))
        style.configure("CardTitle.TLabel", background=COLORS["card"], foreground=COLORS["text"], font=("Segoe UI Semibold", 11))
        style.configure("Field.TLabel", background=COLORS["card"], foreground=COLORS["text"], font=("Segoe UI", 10))
        style.configure("Muted.TLabel", background=COLORS["card"], foreground=COLORS["muted"], font=("Segoe UI", 9))
        style.configure("SurfaceMuted.TLabel", background=COLORS["surface"], foreground=COLORS["muted"], font=("Segoe UI", 9))
        style.configure("NavGroup.TLabel", background=COLORS["surface"], foreground="#64748b", font=("Segoe UI Semibold", 8))
        style.configure("Badge.TLabel", background=COLORS["card_alt"], foreground=COLORS["badge_fg"], font=("Segoe UI Semibold", 9), padding=(8, 3))
        style.configure("DirtyPill.TLabel", background="#3b2606", foreground=COLORS["warning"], font=("Segoe UI Semibold", 9), padding=(10, 4))
        style.configure("OkPill.TLabel", background="#092e22", foreground="#6ee7b7", font=("Segoe UI Semibold", 9), padding=(10, 4))
        style.configure("Status.TLabel", background=COLORS["surface"], foreground=COLORS["muted"], font=("Segoe UI", 9))
        style.configure("StatusDirty.TLabel", background=COLORS["surface"], foreground=COLORS["warning"], font=("Segoe UI Semibold", 9))
        style.configure("StatusOk.TLabel", background=COLORS["surface"], foreground=COLORS["success"], font=("Segoe UI Semibold", 9))

        style.configure(
            "Card.TCheckbutton",
            background=COLORS["card"],
            foreground=COLORS["text"],
            font=("Segoe UI", 10),
        )
        style.map(
            "Card.TCheckbutton",
            background=[("active", COLORS["card"])],
            foreground=[("active", "#ffffff")],
        )

        style.configure(
            "Modern.TEntry",
            fieldbackground=COLORS["input"],
            background=COLORS["input"],
            foreground=COLORS["text"],
            insertcolor="#ffffff",
            selectbackground=COLORS["selection"],
            selectforeground="#ffffff",
            bordercolor=COLORS["border"],
            lightcolor=COLORS["border"],
            darkcolor=COLORS["border"],
            font=("Segoe UI", 10),
            padding=5,
        )
        style.map(
            "Modern.TEntry",
            fieldbackground=[
                ("readonly", COLORS["input_readonly"]),
                ("disabled", COLORS["input_readonly"]),
                ("focus", COLORS["input"]),
            ],
            foreground=[
                ("readonly", COLORS["text_readonly"]),
                ("disabled", COLORS["muted"]),
                ("focus", "#ffffff"),
            ],
            bordercolor=[("focus", COLORS["badge_fg"])],
            selectbackground=[("focus", COLORS["selection"]), ("!focus", COLORS["selection"])],
            selectforeground=[("focus", "#ffffff"), ("!focus", "#ffffff")],
        )

        style.configure(
            "TCombobox",
            fieldbackground=COLORS["input"],
            background=COLORS["card_alt"],
            foreground=COLORS["text"],
            arrowcolor=COLORS["text"],
            insertcolor="#ffffff",
            selectbackground=COLORS["selection"],
            selectforeground="#ffffff",
            bordercolor=COLORS["border"],
            lightcolor=COLORS["border"],
            darkcolor=COLORS["border"],
            padding=4,
        )
        style.map(
            "TCombobox",
            fieldbackground=[
                ("readonly", COLORS["input"]),
                ("disabled", COLORS["input_readonly"]),
                ("active", COLORS["input"]),
                ("focus", COLORS["input"]),
            ],
            background=[
                ("readonly", COLORS["card_alt"]),
                ("active", COLORS["selection"]),
            ],
            foreground=[
                ("readonly", COLORS["text"]),
                ("disabled", COLORS["muted"]),
                ("active", "#ffffff"),
                ("focus", "#ffffff"),
            ],
            selectbackground=[
                ("readonly", COLORS["input"]),
                ("focus", COLORS["selection"]),
                ("!focus", COLORS["selection"]),
            ],
            selectforeground=[
                ("readonly", COLORS["text"]),
                ("focus", "#ffffff"),
                ("!focus", "#ffffff"),
            ],
            bordercolor=[("focus", COLORS["badge_fg"])],
            arrowcolor=[("active", "#ffffff"), ("disabled", COLORS["muted"])],
        )

        style.configure(
            "Accent.TButton",
            background=COLORS["accent"],
            foreground="#ffffff",
            font=("Segoe UI Semibold", 9),
            borderwidth=1,
            bordercolor=COLORS["accent"],
            focuscolor=COLORS["badge_fg"],
            padding=(12, 6),
        )
        style.map(
            "Accent.TButton",
            background=[("active", COLORS["accent_hover"])],
            bordercolor=[("focus", COLORS["badge_fg"])],
        )

        style.configure(
            "Success.TButton",
            background=COLORS["success"],
            foreground="#ffffff",
            font=("Segoe UI Semibold", 10),
            borderwidth=1,
            bordercolor=COLORS["success"],
            focuscolor="#ffffff",
            padding=(12, 6),
        )
        style.map(
            "Success.TButton",
            background=[("active", COLORS["success_hover"])],
            bordercolor=[("focus", "#ffffff")],
        )

        style.configure(
            "Danger.TButton",
            background=COLORS["danger"],
            foreground="#ffffff",
            font=("Segoe UI Semibold", 10),
            borderwidth=1,
            bordercolor=COLORS["danger"],
            focuscolor="#fecaca",
            padding=(12, 6),
        )
        style.map(
            "Danger.TButton",
            background=[("active", COLORS["danger_hover"])],
            bordercolor=[("focus", "#fecaca")],
        )

        style.configure(
            "Ghost.TButton",
            background=COLORS["card_alt"],
            foreground=COLORS["text"],
            font=("Segoe UI", 9),
            borderwidth=1,
            bordercolor=COLORS["border"],
            focuscolor=COLORS["badge_fg"],
            padding=(10, 5),
        )
        style.map(
            "Ghost.TButton",
            background=[("active", COLORS["border"])],
            bordercolor=[("focus", COLORS["badge_fg"])],
        )

        style.configure(
            "Nav.TButton",
            background="#192230",
            foreground="#cbd5e1",
            font=("Segoe UI", 10),
            borderwidth=0,
            anchor="w",
            padding=(10, 7),
        )
        style.map(
            "Nav.TButton",
            background=[("active", COLORS["card_alt"])],
            foreground=[("active", "#ffffff")],
        )
        style.configure(
            "NavActive.TButton",
            background=COLORS["card_alt"],
            foreground="#ffffff",
            font=("Segoe UI Semibold", 10),
            borderwidth=1,
            bordercolor=COLORS["accent"],
            anchor="w",
            padding=(11, 7),
        )
        style.map(
            "NavActive.TButton",
            background=[("active", COLORS["card_alt"])],
            foreground=[("active", "#ffffff")],
        )

        style.configure("Modern.TNotebook", background=COLORS["bg"], darkcolor=COLORS["bg"], lightcolor=COLORS["bg"], borderwidth=0, tabmargins=(14, 10, 14, 0))
        style.configure(
            "Modern.TNotebook.Tab",
            background=COLORS["surface"],
            foreground=COLORS["muted"],
            font=("Segoe UI Semibold", 9),
            padding=(13, 10),
            borderwidth=0,
            lightcolor=COLORS["surface"],
            darkcolor=COLORS["surface"],
            focuscolor=COLORS["card_alt"],
        )
        style.map(
            "Modern.TNotebook.Tab",
            background=[("selected", COLORS["card_alt"]), ("active", "#1d2736")],
            foreground=[("selected", "#ffffff"), ("active", COLORS["text"])],
            padding=[("selected", (13, 10)), ("!selected", (13, 10))],
            expand=[("selected", (0, 0, 0, 0)), ("!selected", (0, 0, 0, 0))],
        )

        style.configure(
            "Vertical.TScrollbar",
            background=COLORS["card_alt"],
            troughcolor=COLORS["input"],
            bordercolor=COLORS["input"],
            arrowcolor=COLORS["muted"],
            relief="flat",
        )
        style.map("Vertical.TScrollbar", background=[("active", COLORS["border"])])
        style.configure("TSeparator", background=COLORS["border"])

        style.configure(
            "Modern.Treeview",
            background=COLORS["input"],
            fieldbackground=COLORS["input"],
            foreground=COLORS["text"],
            rowheight=30,
            borderwidth=1,
            bordercolor=COLORS["border"],
            font=("Segoe UI", 10),
        )
        style.configure(
            "Modern.Treeview.Heading",
            background=COLORS["card_alt"],
            foreground=COLORS["text"],
            font=("Segoe UI Semibold", 9),
            borderwidth=0,
            padding=7,
        )
        style.map("Modern.Treeview", background=[("selected", COLORS["selection"])])

    def _build_header(self) -> None:
        header = ttk.Frame(self.root, style="Surface.TFrame", padding=(18, 14))
        header.pack(fill="x")

        title_box = ttk.Frame(header, style="Surface.TFrame")
        title_box.pack(side="left")
        ttk.Label(title_box, text="Nioh 2 Save Editor", style="Header.TLabel").pack(anchor="w")
        self.file_label_var = tk.StringVar(
            value="No save loaded — click Open Save to select a decrypted PS4 (APP.BIN) or PC (SAVEDATA.BIN) save"
        )
        ttk.Label(title_box, textvariable=self.file_label_var, style="SubHeader.TLabel").pack(anchor="w", pady=(2, 0))

        btn_box = ttk.Frame(header, style="Surface.TFrame")
        btn_box.pack(side="right")
        self.header_dirty_var = tk.StringVar(value="")
        self.header_dirty_pill = ttk.Label(btn_box, textvariable=self.header_dirty_var, style="OkPill.TLabel")
        ttk.Button(btn_box, text="Open Save...", style="Ghost.TButton", command=self._open_dialog).pack(side="left", padx=4)
        ttk.Button(btn_box, text="Save", style="Success.TButton", command=self._save_current).pack(side="left", padx=4)
        ttk.Button(btn_box, text="Save As...", style="Ghost.TButton", command=self._save_as).pack(side="left", padx=(4, 0))

        tk.Frame(self.root, height=1, bg=COLORS["border"]).pack(fill="x")

    def select_page(self, key: str) -> None:
        frame = self._nav_pages.get(key)
        if frame is None:
            return
        self._active_page = key
        for k, f in self._nav_pages.items():
            if k == key:
                f.pack(fill="both", expand=True)
            else:
                f.pack_forget()
        for k, btn in self._nav_buttons.items():
            btn.configure(style="NavActive.TButton" if k == key else "Nav.TButton")

    def _build_tabs(self) -> None:
        self.workspace_frame = ttk.Frame(self.root, style="Bg.TFrame")
        self.workspace_frame.pack(fill="both", expand=True)

        rail = ttk.Frame(self.workspace_frame, style="Surface.TFrame", padding=(10, 14), width=188)
        rail.pack(side="left", fill="y")
        rail.pack_propagate(False)
        tk.Frame(self.workspace_frame, width=1, bg=COLORS["border"]).pack(side="left", fill="y")

        self.content_area = ttk.Frame(self.workspace_frame, style="Bg.TFrame")
        self.content_area.pack(side="left", fill="both", expand=True)

        self._nav_pages: dict[str, ttk.Frame] = {}
        self._nav_buttons: dict[str, ttk.Button] = {}
        self._active_page = ""

        # 1. Storehouse Items
        self.storehouse_tab = ItemTableTab(
            self.content_area,
            self,
            "Storehouse",
            STOREHOUSE_ITEM_START,
            STOREHOUSE_ITEM_SIZE,
            STOREHOUSE_ITEM_SLOTS,
            allow_add=True,
        )
        # 2. Storehouse Gear (4000 x 136B)
        self.storehouse_gear_tab = GearTab(
            self.content_area,
            self,
            "Storehouse Gear",
            allowed_types=[
                "Weapon",
                "Armor - Head Armor",
                "Armor - Torso Armor",
                "Armor - Arm Guards",
                "Armor - Leg Guards",
                "Armor - Foot Guards",
                "Accessory",
                "Soul Core",
            ],
            add_categories=[
                "All Gear",
                "Weapon",
                "All Armor",
                "Armor - Head Armor",
                "Armor - Torso Armor",
                "Armor - Arm Guards",
                "Armor - Leg Guards",
                "Armor - Foot Guards",
                "Accessory",
                "Soul Core",
            ],
            show_yokai_gauge=True,
            show_fam=True,
            show_category_col=True,
            start_offset=STOREHOUSE_GEAR_START,
            slot_size=STOREHOUSE_GEAR_SIZE,
            slot_count=STOREHOUSE_GEAR_SLOTS,
            backing_attr="storehouse_gear",
        )
        # 3. Carried Inventory
        self.inventory_tab = ItemTableTab(
            self.content_area,
            self,
            "Inventory",
            ITEM_START,
            ITEM_SIZE,
            ITEM_SLOTS,
            allow_add=True,
        )
        # 4. Weapons
        self.weapons_tab = GearTab(
            self.content_area,
            self,
            "Weapons",
            allowed_types=["Weapon"],
            add_categories=["Weapon"],
            show_yokai_gauge=True,
            show_fam=True,
            show_category_col=False,
        )
        # 5. Armor
        self.armor_tab = GearTab(
            self.content_area,
            self,
            "Armor",
            allowed_types=[
                "Armor - Head Armor",
                "Armor - Torso Armor",
                "Armor - Arm Guards",
                "Armor - Leg Guards",
                "Armor - Foot Guards",
            ],
            add_categories=[
                "All Armor",
                "Armor - Head Armor",
                "Armor - Torso Armor",
                "Armor - Arm Guards",
                "Armor - Leg Guards",
                "Armor - Foot Guards",
            ],
            show_yokai_gauge=False,
            show_fam=True,
            show_category_col=True,
        )
        # 6. Accessories
        self.accessories_tab = GearTab(
            self.content_area,
            self,
            "Accessories",
            allowed_types=["Accessory"],
            add_categories=["Accessory"],
            show_yokai_gauge=False,
            show_fam=False,
            show_category_col=False,
        )
        # 7. Soul Cores (rarity does not apply to Soul Cores)
        self.soul_cores_tab = GearTab(
            self.content_area,
            self,
            "Soul Cores",
            allowed_types=["Soul Core"],
            add_categories=["Soul Core"],
            show_yokai_gauge=False,
            show_fam=False,
            show_category_col=False,
            show_rarity=False,
        )
        # 7. Scrolls
        self.scrolls_tab = ttk.Frame(self.content_area, style="Bg.TFrame")
        self._build_scrolls_tab()
        # 8. Character Stats
        self.stats_tab = ttk.Frame(self.content_area, style="Bg.TFrame")
        self._build_stats_tab()
        # 9. Skill Points
        self.skills_tab = ttk.Frame(self.content_area, style="Bg.TFrame")
        self._build_skills_tab()

        nav_groups: list[tuple[str, list[tuple[str, str, ttk.Frame]]]] = [
            ("ITEMS", [
                ("inventory", "Inventory", self.inventory_tab),
                ("storehouse", "Storehouse", self.storehouse_tab),
            ]),
            ("EQUIPMENT", [
                ("weapons", "Weapons", self.weapons_tab),
                ("armor", "Armor", self.armor_tab),
                ("accessories", "Accessories", self.accessories_tab),
                ("soul_cores", "Soul Cores", self.soul_cores_tab),
                ("storehouse_gear", "Storehouse Gear", self.storehouse_gear_tab),
            ]),
            ("CHARACTER", [
                ("stats", "Character Stats", self.stats_tab),
                ("skills", "Skill Points", self.skills_tab),
                ("scrolls", "Scrolls", self.scrolls_tab),
            ]),
        ]
        for g_idx, (grp_title, items) in enumerate(nav_groups):
            if g_idx > 0:
                tk.Frame(rail, height=1, bg=COLORS["border"]).pack(fill="x", padx=4, pady=(10, 8))
            ttk.Label(rail, text=grp_title, style="NavGroup.TLabel").pack(
                anchor="w", padx=4, pady=(0, 4)
            )
            for key, label, frame in items:
                self._nav_pages[key] = frame
                btn = ttk.Button(
                    rail,
                    text=label,
                    style="Nav.TButton",
                    cursor="hand2",
                    command=lambda k=key: self.select_page(k),
                )
                btn.pack(fill="x", padx=(6, 0), pady=2)
                self._nav_buttons[key] = btn

        self.select_page("inventory")

    def _build_statusbar(self) -> None:
        tk.Frame(self.root, height=1, bg=COLORS["border"]).pack(fill="x", side="bottom")
        bar = ttk.Frame(self.root, style="Surface.TFrame", padding=(16, 8))
        bar.pack(fill="x", side="bottom")
        self.status_badge_var = tk.StringVar(value="Ready")
        self.status_badge = ttk.Label(bar, textvariable=self.status_badge_var, style="Status.TLabel")
        self.status_badge.pack(side="left")
        self.status_var = tk.StringVar(value="Open a decrypted save to begin (Ctrl+O).")
        ttk.Label(bar, textvariable=self.status_var, style="Status.TLabel").pack(side="left", padx=(6, 0))
        ttk.Label(
            bar,
            text="Ctrl+O Open  •  Ctrl+S Save  •  Ctrl+F Search  •  Space Toggle Check",
            style="Status.TLabel",
        ).pack(side="right")

    def update_status(self, msg: str) -> None:
        if self.doc.dirty:
            self.status_badge_var.set("● Unsaved changes  |")
            self.status_badge.configure(style="StatusDirty.TLabel")
            self.header_dirty_var.set("● Unsaved Changes")
            self.header_dirty_pill.configure(style="DirtyPill.TLabel")
            if not self.header_dirty_pill.winfo_manager():
                self.header_dirty_pill.pack(side="left", padx=(0, 8), before=self.header_dirty_pill.master.winfo_children()[1])
            self.root.title("* Nioh 2 Save Editor")
        else:
            self.status_badge_var.set("✓ Synced  |")
            self.status_badge.configure(style="StatusOk.TLabel")
            if self.doc.data:
                self.header_dirty_var.set("✓ Synced")
                self.header_dirty_pill.configure(style="OkPill.TLabel")
                if not self.header_dirty_pill.winfo_manager():
                    self.header_dirty_pill.pack(side="left", padx=(0, 8), before=self.header_dirty_pill.master.winfo_children()[1])
            else:
                self.header_dirty_pill.pack_forget()
            self.root.title("Nioh 2 Save Editor")
        self.status_var.set(msg)

    def refresh_gear_tabs(self, backing_attr: str = "weapons") -> None:
        if backing_attr == "storehouse_gear":
            self.storehouse_gear_tab.refresh_tree()
        else:
            self.weapons_tab.refresh_tree()
            self.armor_tab.refresh_tree()
            self.accessories_tab.refresh_tree()
            self.soul_cores_tab.refresh_tree()

    def _build_effect_rows(
        self,
        eff_frame: ttk.Frame,
        combos_out: list[SearchableCombo],
        mags_out: list[tk.StringVar],
        lock_first: bool = False,
        effect_scope: str | Any = "All Effects",
    ) -> None:
        init_scope = effect_scope() if callable(effect_scope) else effect_scope
        scoped_effects = filter_effects_for_scope(self.doc.effect_dropdown, init_scope)
        for i in range(7):
            is_locked = lock_first and i == 0
            ttk.Label(eff_frame, text=f"#{i+1}", style="Muted.TLabel").grid(row=i, column=0, padx=(0, 6), pady=3)
            cb_var = tk.StringVar()
            cb = SearchableCombo(
                eff_frame,
                scoped_effects,
                textvariable=cb_var,
                width=20,
                state="disabled" if is_locked else "normal",
            )
            cb._cb_var = cb_var  # type: ignore[attr-defined]
            cb.grid(row=i, column=1, sticky="ew", padx=(0, 4), pady=3)
            btn = ttk.Button(
                eff_frame,
                text="Locked" if is_locked else "Search...",
                style="Ghost.TButton",
                state="disabled" if is_locked else "normal",
                command=lambda idx=i, combo=cb, sc=effect_scope: EffectPickerModal(
                    eff_frame,
                    f"Slot #{idx + 1}",
                    self.doc.effect_dropdown,
                    lambda val, c=combo: c.set(val),
                    default_scope=sc() if callable(sc) else sc,
                ),
            )
            btn.grid(row=i, column=2, padx=(0, 6), pady=3)
            mv = tk.StringVar()
            ttk.Entry(
                eff_frame,
                textvariable=mv,
                width=7,
                style="Modern.TEntry",
                state="readonly" if is_locked else "normal",
            ).grid(row=i, column=3, padx=(0, 6), pady=3)

            pv = tk.StringVar(value="")
            if not is_locked:
                def _refresh_preview(*_args: Any, c_var: tk.StringVar = cb_var, m_var: tk.StringVar = mv, p_var: tk.StringVar = pv) -> None:
                    hex_part = c_var.get().split(" - ", 1)[0].strip().upper()
                    if not hex_part or hex_part in ("FFFF", "FFFFFFFF"):
                        p_var.set("")
                        return
                    info = self.doc.effects_by_id.get(hex_part[-4:])
                    p_var.set(format_effect_preview(info, m_var.get()))

                cb_var.trace_add("write", _refresh_preview)
                mv.trace_add("write", _refresh_preview)

            ttk.Label(eff_frame, textvariable=pv, style="Muted.TLabel", width=16, anchor="w").grid(
                row=i, column=4, sticky="w", pady=3
            )
            combos_out.append(cb)
            mags_out.append(mv)
        ttk.Label(
            eff_frame,
            text="Tip: Pick an ID whose [Cap] matches your goal (e.g. [Cap: 10] vs [Cap: 50]). Imbue/some stats also scale with Level & Familiarity.",
            style="Muted.TLabel",
            wraplength=520,
            justify="left",
        ).grid(row=7, column=0, columnspan=5, sticky="w", pady=(6, 0))
        eff_frame.columnconfigure(1, weight=1)

    # -- Scrolls Tab --------------------------------------------------------
    def _build_scrolls_tab(self) -> None:
        bar = ttk.Frame(self.scrolls_tab, style="Surface.TFrame", padding=(12, 10))
        bar.pack(fill="x", padx=12, pady=(12, 8))
        self.scroll_filter_var = tk.StringVar()
        ttk.Label(bar, text="Search:", style="SurfaceMuted.TLabel").pack(side="left", padx=(0, 6))
        self.scroll_search_entry = ttk.Entry(bar, textvariable=self.scroll_filter_var, width=28, style="Modern.TEntry")
        self.scroll_search_entry.pack(side="left", padx=(0, 4))
        self.scroll_search_entry.bind("<KeyRelease>", lambda e: schedule_debounce(self.scrolls_tab, "_search_job", self._refresh_scrolls_tree, e))
        ttk.Button(
            bar,
            text="×",
            style="Ghost.TButton",
            width=2,
            command=lambda: (self.scroll_filter_var.set(""), self._refresh_scrolls_tree()),
        ).pack(side="left", padx=(0, 6))
        ttk.Button(
            bar,
            text="Clear",
            style="Ghost.TButton",
            command=lambda: (self.scroll_filter_var.set(""), self._refresh_scrolls_tree()),
        ).pack(side="left", padx=(0, 12))
        self.scroll_count_var = tk.StringVar(value=f"0 / {SCROLL_SLOTS} slots")
        ttk.Label(bar, textvariable=self.scroll_count_var, style="Badge.TLabel").pack(side="left")

        body = ttk.Frame(self.scrolls_tab, style="Bg.TFrame")
        body.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        body.columnconfigure(0, weight=3)
        body.columnconfigure(1, weight=2)
        body.rowconfigure(0, weight=1)

        left = ttk.Frame(body, style="Card.TFrame", padding=10)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        left.rowconfigure(0, weight=1)
        left.columnconfigure(0, weight=1)

        cols = ("slot", "id", "name", "tier", "level")
        self.scroll_tree = ttk.Treeview(left, columns=cols, show="headings", style="Modern.Treeview")
        self._scroll_sort_col = "slot"
        self._scroll_sort_desc = False
        for col, title, w in (("slot", "Slot", 55), ("id", "ID", 70), ("name", "Scroll Name", 240), ("tier", "Tier", 65), ("level", "Level", 70)):
            self.scroll_tree.heading(col, text=title, command=lambda c=col: self._sort_scrolls(c))
            self.scroll_tree.column(col, width=w, anchor="w" if col == "name" else "center")
        self.scroll_tree.tag_configure("even", background=COLORS["input"])
        self.scroll_tree.tag_configure("odd", background=COLORS["row_alt"])
        for r_idx, r_col in RARITY_COLORS.items():
            self.scroll_tree.tag_configure(f"rarity_{r_idx}", foreground=r_col)
        vsb = ttk.Scrollbar(left, orient="vertical", command=self.scroll_tree.yview)
        self.scroll_tree.configure(yscrollcommand=vsb.set)
        self.scroll_tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        self.scroll_tree.bind("<<TreeviewSelect>>", self._on_scroll_select)

        right_outer = ttk.Frame(body, style="Card.TFrame")
        right_outer.grid(row=0, column=1, sticky="nsew")
        right = self._make_scrollable_panel(right_outer)
        ttk.Label(right, text="Scroll Editor", style="CardTitle.TLabel").pack(anchor="w", pady=(0, 8))

        props = ttk.Frame(right, style="Card.TFrame")
        props.pack(fill="x")
        self.scroll_vars: dict[str, tk.StringVar] = {}
        for idx, (k, lbl) in enumerate([
            ("item_id_1", "Item ID (Hex)"),
            ("level_1", "Level 1"),
            ("level_2", "Level 2"),
            ("tier", "Tier"),
            ("locked", "Locked"),
            ("attempts", "Attempts"),
        ]):
            r, c = divmod(idx, 2)
            ttk.Label(props, text=lbl, style="Field.TLabel").grid(row=r, column=c * 2, sticky="w", padx=(0, 6), pady=4)
            var = tk.StringVar()
            self.scroll_vars[k] = var
            ttk.Entry(props, textvariable=var, width=12, style="Modern.TEntry").grid(row=r, column=c * 2 + 1, sticky="ew", padx=(0, 12), pady=4)

        ttk.Label(right, text="Scroll Effects", style="CardTitle.TLabel").pack(anchor="w", pady=(12, 6))
        eff_frame = ttk.Frame(right, style="Card.TFrame")
        eff_frame.pack(fill="x")
        self.scroll_eff_combos: list[SearchableCombo] = []
        self.scroll_eff_mags: list[tk.StringVar] = []
        self._build_effect_rows(eff_frame, self.scroll_eff_combos, self.scroll_eff_mags)

        def _mark_scroll_pending(*_a: Any) -> None:
            if not self._suspend_scroll_trace and self.selected_scroll_slot is not None:
                self._pending_scroll_edit = True

        for var in self.scroll_vars.values():
            var.trace_add("write", _mark_scroll_pending)
        for i in range(7):
            self.scroll_eff_combos[i]._cb_var.trace_add("write", _mark_scroll_pending)
            self.scroll_eff_mags[i].trace_add("write", _mark_scroll_pending)

        s_btns = ttk.Frame(right, style="Card.TFrame")
        s_btns.pack(fill="x", pady=(14, 0))
        ttk.Button(s_btns, text="Apply Scroll", style="Accent.TButton", command=self._apply_scroll).pack(
            side="left", padx=(0, 8)
        )
        ttk.Button(s_btns, text="Delete Scroll", style="Danger.TButton", command=self._delete_scroll).pack(side="left")

    def _sort_scrolls(self, col: str) -> None:
        if self._scroll_sort_col == col:
            self._scroll_sort_desc = not self._scroll_sort_desc
        else:
            self._scroll_sort_col = col
            self._scroll_sort_desc = False
        self._refresh_scrolls_tree()

    def _refresh_scrolls_tree(self) -> None:
        self.scroll_tree.delete(*self.scroll_tree.get_children())
        q = self.scroll_filter_var.get().strip().lower()
        rows: list[tuple[dict[str, Any], str, str]] = []
        for s in self.scrolls:
            if not self.doc.is_known_item(s["item_id_1"]):
                continue
            hx, name, cat = self.doc.lookup_item(s["item_id_1"])
            if cat != "Scrolls":
                continue
            if q and q not in name.lower() and q not in hx.lower():
                continue
            rows.append((s, hx, name))

        key_funcs = {
            "slot": lambda x: x[0]["slot"],
            "id": lambda x: x[1],
            "name": lambda x: x[2].lower(),
            "tier": lambda x: x[0]["tier"],
            "level": lambda x: x[0]["level_1"],
        }
        rows.sort(key=key_funcs.get(self._scroll_sort_col, key_funcs["slot"]), reverse=self._scroll_sort_desc)
        total_scrolls = sum(
            1 for s in self.scrolls
            if self.doc.is_known_item(s["item_id_1"]) and self.doc.lookup_item(s["item_id_1"])[2] == "Scrolls"
        )
        for idx, (s, hx, name) in enumerate(rows):
            tag = "even" if idx % 2 == 0 else "odd"
            r_tag = f"rarity_{max(0, min(5, int(s['tier'])))}"
            self.scroll_tree.insert(
                "",
                "end",
                iid=str(s["slot"]),
                values=(s["slot"], hx, name, s["tier"], s["level_1"]),
                tags=(tag, r_tag),
            )
        self.scroll_count_var.set(f"{len(rows)} shown / {total_scrolls} items ({SCROLL_SLOTS} slots)")

    def _on_scroll_select(self, _ev: tk.Event) -> None:
        sel = self.scroll_tree.selection()
        if not sel:
            return
        slot = int(sel[0])
        self._suspend_scroll_trace = True
        try:
            self.selected_scroll_slot = slot
            s = self.scrolls[slot]
            for k, var in self.scroll_vars.items():
                if k == "item_id_1":
                    var.set(swap_endian_hex(f"{s[k]:04X}"))
                else:
                    var.set(str(s[k]))
            for i in range(7):
                eff = s["effects"][i]
                if eff["id"] == 0xFFFFFFFF:
                    self.scroll_eff_combos[i].set("FFFFFFFF - Empty")
                else:
                    hx = f"{eff['id']:08X}"[-4:]
                    match = self.doc.effect_dropdown_by_id.get(hx, "")
                    self.scroll_eff_combos[i].set(match or f"{eff['id']:08X}")
                self.scroll_eff_mags[i].set(str(eff["mag"]))
        finally:
            self._pending_scroll_edit = False
            self._suspend_scroll_trace = False

    def _apply_scroll(self) -> None:
        if self.selected_scroll_slot is None:
            return
        s = self.scrolls[self.selected_scroll_slot]
        updated = dict(s)
        updated["effects"] = [dict(e) for e in s["effects"]]
        bounds = {
            "item_id_1": 0xFFFF,
            "level_1": 0xFFFF,
            "level_2": 0xFFFF,
            "tier": 0xFF,
            "locked": 0xFF,
            "attempts": 0xFF,
        }
        try:
            for k, var in self.scroll_vars.items():
                if k == "item_id_1":
                    val = int(swap_endian_hex(var.get()), 16)
                    updated["item_id_1"] = val
                    if val != s["item_id_1"]:
                        updated["item_id_2"] = val
                else:
                    val = int(var.get().strip())
                    if val < 0 or val > bounds[k]:
                        raise ValueError(f"{k} must be between 0 and {bounds[k]}")
                    updated[k] = val
            for i in range(7):
                chosen = self.scroll_eff_combos[i].get().strip()
                hex_part = chosen.split(" - ", 1)[0].strip().upper()
                if not hex_part or hex_part in ("FFFF", "FFFFFFFF"):
                    updated["effects"][i]["id"] = 0xFFFFFFFF
                    updated["effects"][i]["mag"] = 0
                else:
                    eid = int(hex_part, 16)
                    if eid < 0 or eid > 0xFFFFFFFF:
                        raise ValueError(f"Effect #{i+1} ID out of range")
                    mag = int(self.scroll_eff_mags[i].get().strip() or "0")
                    if mag < 0 or mag > 0xFFFFFFFF:
                        raise ValueError(f"Effect #{i+1} magnitude must be 0..{0xFFFFFFFF}")
                    updated["effects"][i]["id"] = eid
                    updated["effects"][i]["mag"] = mag
            validate_no_duplicate_effects(self.doc.effects_by_id, updated["effects"], start_idx=0)
            self.doc.write_scroll(updated)
        except ValueError as exc:
            messagebox.showerror("Invalid Input", f"Invalid scroll value: {exc}")
            return
        self.scrolls[self.selected_scroll_slot] = updated
        self._refresh_scrolls_tree()
        if str(updated["slot"]) in self.scroll_tree.get_children():
            self.scroll_tree.selection_set(str(updated["slot"]))
        self._pending_scroll_edit = False
        self.update_status(f"Updated scroll slot {updated['slot']} (remember to Save).")

    def _delete_scroll(self) -> None:
        if self.selected_scroll_slot is None:
            return
        if not messagebox.askyesno("Confirm", f"Delete scroll slot {self.selected_scroll_slot}?"):
            return
        slot = self.selected_scroll_slot
        self.doc.clear_scroll_slot(slot)
        self.scrolls[slot]["item_id_1"] = 0xFFFF
        self.scrolls[slot]["item_id_2"] = 0
        self._suspend_scroll_trace = True
        try:
            self.selected_scroll_slot = None
            for var in self.scroll_vars.values():
                var.set("")
            for cb, mv in zip(self.scroll_eff_combos, self.scroll_eff_mags):
                cb.set("")
                mv.set("")
        finally:
            self._pending_scroll_edit = False
            self._suspend_scroll_trace = False
        self._refresh_scrolls_tree()
        self.update_status("Deleted scroll cleanly (remember to Save).")

    # -- Character Stats Tab ------------------------------------------------
    def _build_stats_tab(self) -> None:
        wrapper = ttk.Frame(self.stats_tab, style="Bg.TFrame", padding=16)
        wrapper.pack(fill="both", expand=True)

        cards_row = ttk.Frame(wrapper, style="Bg.TFrame")
        cards_row.pack(fill="both", expand=True)
        for c in range(3):
            cards_row.columnconfigure(c, weight=1)

        self.stat_vars: dict[str, tk.StringVar] = {}
        groups = ["Resources", "Core Attributes", "Proficiencies"]
        for col_idx, group_name in enumerate(groups):
            card = ttk.Frame(cards_row, style="Card.TFrame", padding=16)
            card.grid(row=0, column=col_idx, sticky="nsew", padx=(0 if col_idx == 0 else 8, 0))
            ttk.Label(card, text=group_name, style="CardTitle.TLabel").pack(anchor="w", pady=(0, 12))

            grid = ttk.Frame(card, style="Card.TFrame")
            grid.pack(fill="x")
            grid.columnconfigure(1, weight=1)
            row_idx = 0
            for name, _off, _sz, grp in STAT_OFFSETS:
                if grp != group_name:
                    continue
                ttk.Label(grid, text=name, style="Field.TLabel").grid(row=row_idx, column=0, sticky="w", pady=5, padx=(0, 10))
                var = tk.StringVar()
                self.stat_vars[name] = var
                ttk.Entry(grid, textvariable=var, style="Modern.TEntry").grid(row=row_idx, column=1, sticky="ew", pady=5)
                row_idx += 1

        def _mark_stats_pending(*_a: Any) -> None:
            if not self._suspend_stats_trace and self.doc.data:
                self._pending_stats_edit = True

        for sv in self.stat_vars.values():
            sv.trace_add("write", _mark_stats_pending)

        btn_bar = ttk.Frame(wrapper, style="Bg.TFrame")
        btn_bar.pack(fill="x", pady=(12, 0))
        ttk.Button(btn_bar, text="Reload Stats", style="Ghost.TButton", command=self._refresh_stats).pack(side="left", padx=(0, 8))
        ttk.Button(btn_bar, text="Apply Stats", style="Accent.TButton", command=self._apply_stats).pack(side="left")

    def _refresh_stats(self) -> None:
        if not self.doc.data:
            return
        self._suspend_stats_trace = True
        try:
            for name, off, sz, _ in STAT_OFFSETS:
                self.stat_vars[name].set(str(read_le(self.doc.data, off, sz)))
        finally:
            self._pending_stats_edit = False
            self._suspend_stats_trace = False

    def _apply_stats(self) -> None:
        if not self.doc.data:
            messagebox.showwarning("No Save Loaded", "Open a save file first.")
            return
        pending: list[tuple[int, int, int]] = []
        try:
            for name, off, sz, _ in STAT_OFFSETS:
                val = int(self.stat_vars[name].get().strip())
                max_val = (1 << (8 * sz)) - 1
                if val < 0 or val > max_val:
                    raise ValueError(f"{name} must be between 0 and {max_val}")
                pending.append((off, val, sz))
        except ValueError as exc:
            messagebox.showerror("Invalid Input", f"Invalid stat value: {exc}")
            return
        for off, val, sz in pending:
            write_le(self.doc.data, off, val, sz)
        self.doc.dirty = True
        self._pending_stats_edit = False
        self._refresh_skills()
        self.update_status("Updated Character Stats (remember to Save).")

    # -- Skill Points Tab ---------------------------------------------------
    def _build_skills_tab(self) -> None:
        outer = ttk.Frame(self.skills_tab, style="Bg.TFrame")
        outer.pack(fill="both", expand=True)
        outer.rowconfigure(0, weight=1)
        outer.columnconfigure(0, weight=1)

        scroll_host = ttk.Frame(outer, style="Bg.TFrame")
        scroll_host.grid(row=0, column=0, sticky="nsew")
        canvas = tk.Canvas(scroll_host, bg=COLORS["bg"], highlightthickness=0, bd=0)
        vsb = ttk.Scrollbar(scroll_host, orient="vertical", command=canvas.yview)
        wrapper = ttk.Frame(canvas, style="Bg.TFrame", padding=16)
        win_id = canvas.create_window((0, 0), window=wrapper, anchor="nw")
        canvas.configure(yscrollcommand=vsb.set)
        wrapper.bind("<Configure>", lambda _e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda e: canvas.itemconfigure(win_id, width=e.width))
        canvas.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        scroll_host.rowconfigure(0, weight=1)
        scroll_host.columnconfigure(0, weight=1)

        body = ttk.Frame(wrapper, style="Bg.TFrame")
        body.pack(fill="both", expand=True)
        body.columnconfigure(0, weight=1)
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)

        # name -> {"pts", "bonus", "prof", "lvl", "cap"}
        self.skill_vars: dict[str, dict[str, tk.StringVar]] = {}
        self.skill_add_var = tk.StringVar(value="10")

        for col_idx, (grp_name, card_title) in enumerate(
            [
                ("Weapons", "Weapon Skill Points & Proficiencies"),
                ("Core Trees", "Samurai, Ninjutsu, Onmyo & Shiftling"),
            ]
        ):
            card = ttk.Frame(body, style="Card.TFrame", padding=16)
            card.grid(row=0, column=col_idx, sticky="nsew", padx=(0 if col_idx == 0 else 8, 8 if col_idx == 0 else 0))
            ttk.Label(card, text=card_title, style="CardTitle.TLabel").pack(anchor="w", pady=(0, 10))

            grid = ttk.Frame(card, style="Card.TFrame")
            grid.pack(fill="x")
            headers = ("Tree", "Skill Pts", "Bonus", "Proficiency", "Prof Lv", "Cap")
            for c, title in enumerate(headers):
                ttk.Label(grid, text=title, style="Muted.TLabel").grid(
                    row=0, column=c, sticky="w" if c == 0 else "ew", padx=(0, 6), pady=(0, 6)
                )
            for c in range(1, 6):
                grid.columnconfigure(c, weight=1)

            row_idx = 1
            for name, _pts_off, prof_off, grp in SKILL_TREE_TABLE:
                if grp != grp_name:
                    continue
                ttk.Label(grid, text=name, style="Field.TLabel").grid(row=row_idx, column=0, sticky="w", padx=(0, 8), pady=3)
                entry_vars: dict[str, tk.StringVar] = {
                    "pts": tk.StringVar(),
                    "bonus": tk.StringVar(),
                }
                ttk.Entry(grid, textvariable=entry_vars["pts"], width=7, style="Modern.TEntry").grid(
                    row=row_idx, column=1, sticky="ew", padx=(0, 6), pady=3
                )
                ttk.Entry(grid, textvariable=entry_vars["bonus"], width=6, style="Modern.TEntry").grid(
                    row=row_idx, column=2, sticky="ew", padx=(0, 6), pady=3
                )
                if prof_off is not None:
                    entry_vars["prof"] = tk.StringVar()
                    entry_vars["lvl"] = tk.StringVar()
                    entry_vars["cap"] = tk.StringVar()
                    ttk.Entry(grid, textvariable=entry_vars["prof"], width=10, style="Modern.TEntry").grid(
                        row=row_idx, column=3, sticky="ew", padx=(0, 6), pady=3
                    )
                    ttk.Entry(grid, textvariable=entry_vars["lvl"], width=5, style="Modern.TEntry").grid(
                        row=row_idx, column=4, sticky="ew", padx=(0, 6), pady=3
                    )
                    ttk.Entry(grid, textvariable=entry_vars["cap"], width=5, style="Modern.TEntry").grid(
                        row=row_idx, column=5, sticky="ew", pady=3
                    )
                else:
                    ttk.Label(grid, text="—", style="Muted.TLabel").grid(row=row_idx, column=3, columnspan=3)
                self.skill_vars[name] = entry_vars
                row_idx += 1

            if grp_name == "Core Trees":
                ttk.Label(
                    card,
                    text=(
                        "Skill Pts (+0) and Bonus (+4) verified by diffing APP.BIN vs maxed.BIN.\n"
                        "Spent points (+8) are preserved automatically. Splitstaff & Fists require DLC1/DLC2."
                    ),
                    style="Muted.TLabel",
                    wraplength=460,
                ).pack(anchor="w", pady=(14, 0))

        # Action Bar
        btn_bar = ttk.Frame(wrapper, style="Bg.TFrame")
        btn_bar.pack(fill="x", pady=(12, 0))
        ttk.Label(btn_bar, text="Add amount:", style="Field.TLabel").pack(side="left", padx=(0, 6))
        ttk.Entry(btn_bar, textvariable=self.skill_add_var, width=7, style="Modern.TEntry").pack(side="left", padx=(0, 8))
        ttk.Button(btn_bar, text="+N All Skill Pts", style="Ghost.TButton", command=self._add_all_skill_points).pack(side="left", padx=(0, 6))
        ttk.Button(btn_bar, text="Max Skill Pts (9999)", style="Ghost.TButton", command=self._max_all_skill_points).pack(side="left", padx=(0, 6))
        ttk.Button(btn_bar, text="Max Prof (999,999)", style="Ghost.TButton", command=self._max_all_proficiencies).pack(side="left", padx=(0, 12))
        ttk.Button(btn_bar, text="Reload", style="Ghost.TButton", command=self._refresh_skills).pack(side="left", padx=(0, 6))
        ttk.Button(btn_bar, text="Apply Skill Points", style="Accent.TButton", command=self._apply_skills).pack(side="left")

    def _refresh_skills(self) -> None:
        if not self.doc.data:
            return
        for name, pts_off, prof_off, _grp in SKILL_TREE_TABLE:
            v = self.skill_vars[name]
            v["pts"].set(str(read_le(self.doc.data, pts_off, 4)))
            v["bonus"].set(str(read_le(self.doc.data, pts_off + 4, 4)))
            if prof_off is not None:
                v["prof"].set(str(read_le(self.doc.data, prof_off, 4)))
                v["lvl"].set(str(read_le(self.doc.data, prof_off + 4, 4)))
                v["cap"].set(str(read_le(self.doc.data, prof_off + 8, 4)))
        self._pending_skills_edit = False

    def _get_add_delta(self) -> int | None:
        try:
            return int(self.skill_add_var.get().strip())
        except ValueError:
            messagebox.showerror("Invalid Input", "Enter a whole number for Add amount.")
            return None

    def _add_all_skill_points(self) -> None:
        if not self.doc.data:
            messagebox.showwarning("No Save Loaded", "Open a save file first.")
            return
        delta = self._get_add_delta()
        if delta is None:
            return
        for name, _pts_off, _prof_off, _grp in SKILL_TREE_TABLE:
            var = self.skill_vars[name]["pts"]
            try:
                cur = int(var.get().strip() or "0")
            except ValueError:
                cur = 0
            var.set(str(max(0, min(0xFFFFFFFF, cur + delta))))
        self._pending_skills_edit = True
        self.update_status(f"Added {delta:+d} to all Skill Pts fields (click Apply Skill Points to commit).")

    def _max_all_skill_points(self) -> None:
        if not self.doc.data:
            messagebox.showwarning("No Save Loaded", "Open a save file first.")
            return
        for name, _pts_off, _prof_off, _grp in SKILL_TREE_TABLE:
            self.skill_vars[name]["pts"].set("9999")
        self._pending_skills_edit = True
        self.update_status("Set all Skill Pts fields to 9999 (click Apply Skill Points to commit).")

    def _max_all_proficiencies(self) -> None:
        if not self.doc.data:
            messagebox.showwarning("No Save Loaded", "Open a save file first.")
            return
        for name, _pts_off, prof_off, _grp in SKILL_TREE_TABLE:
            if prof_off is not None:
                self.skill_vars[name]["prof"].set("999999")
        self._pending_skills_edit = True
        self.update_status("Set all proficiency fields to 999999 (click Apply Skill Points to commit).")

    def _apply_skills(self) -> None:
        if not self.doc.data:
            messagebox.showwarning("No Save Loaded", "Open a save file first.")
            return
        pending: list[tuple[int, int]] = []
        try:
            for name, pts_off, prof_off, _grp in SKILL_TREE_TABLE:
                v = self.skill_vars[name]
                fields: list[tuple[str, int, tk.StringVar]] = [
                    ("Skill Pts", pts_off, v["pts"]),
                    ("Bonus", pts_off + 4, v["bonus"]),
                ]
                if prof_off is not None:
                    fields.extend(
                        [
                            ("Proficiency", prof_off, v["prof"]),
                            ("Prof Lv", prof_off + 4, v["lvl"]),
                            ("Cap", prof_off + 8, v["cap"]),
                        ]
                    )
                for sub_label, sub_off, var in fields:
                    val = int(var.get().strip())
                    if val < 0 or val > 0xFFFFFFFF:
                        raise ValueError(f"{name} {sub_label} must be between 0 and {0xFFFFFFFF}")
                    pending.append((sub_off, val))
        except ValueError as exc:
            messagebox.showerror("Invalid Input", f"Invalid skill value: {exc}")
            return
        for off, val in pending:
            write_le(self.doc.data, off, val, 4)
        self.doc.dirty = True
        self._pending_skills_edit = False
        self._refresh_stats()
        self.update_status("Updated Skill Points & Proficiencies (remember to Save).")

    # -- File Operations ----------------------------------------------------
    def _open_dialog(self) -> None:
        if not self._confirm_discard_if_dirty():
            return
        path_str = filedialog.askopenfilename(
            title="Select Decrypted Nioh 2 Save (PS4 APP.BIN / PC SAVEDATA.BIN)",
            initialdir=str(self.base_dir),
            filetypes=[("Nioh 2 Save Files", "*.BIN;*.bin"), ("All Files", "*.*")],
        )
        if path_str:
            self._load_path(Path(path_str))

    def _load_path(self, path: Path) -> None:
        try:
            self.doc.load(path)
        except Exception as exc:
            messagebox.showerror("Load Error", str(exc))
            return

        if self.empty_overlay.winfo_ismapped():
            self.empty_overlay.place_forget()

        enc_state = "Plaintext" if self.doc.already_decrypted else "Encrypted"
        self.file_label_var.set(f"{self.doc.mode} ({enc_state})  •  {path}")

        self.selected_scroll_slot = None
        self.scroll_filter_var.set("")
        for var in self.scroll_vars.values():
            var.set("")
        for cb, mv in zip(self.scroll_eff_combos, self.scroll_eff_mags):
            cb.set("")
            mv.set("")

        self.storehouse_tab.reload()
        self.storehouse_gear = self.doc.parse_gear_table(
            STOREHOUSE_GEAR_START, STOREHOUSE_GEAR_SIZE, STOREHOUSE_GEAR_SLOTS
        )
        self.storehouse_gear_tab.reload()
        self.inventory_tab.reload()
        self.weapons = self.doc.parse_weapons()
        self.weapons_tab.reload()
        self.armor_tab.reload()
        self.accessories_tab.reload()
        self.soul_cores_tab.reload()
        self.scrolls = self.doc.parse_scrolls()
        self._refresh_scrolls_tree()
        self._refresh_stats()
        self._refresh_skills()
        self.update_status(f"Loaded {path.name} successfully.")

    def _save_current(self) -> None:
        if not self.doc.data:
            messagebox.showwarning("No Save Loaded", "Open a save file first.")
            return
        if not self._check_pending_edits_before_save():
            return
        try:
            saved = self.doc.save(make_backup=True)
            self.update_status(f"Saved to {saved.name} (backup created).")
            messagebox.showinfo("Saved", f"Save written to:\n{saved}\n\nA .bak backup was preserved.")
        except Exception as exc:
            messagebox.showerror("Save Error", str(exc))

    def _save_as(self) -> None:
        if not self.doc.data:
            messagebox.showwarning("No Save Loaded", "Open a save file first.")
            return
        if not self._check_pending_edits_before_save():
            return
        path_str = filedialog.asksaveasfilename(
            title="Save Nioh 2 File As",
            defaultextension=".BIN",
            filetypes=[("Save Files", "*.BIN;*.bin"), ("All Files", "*.*")],
        )
        if not path_str:
            return
        try:
            saved = self.doc.save(Path(path_str), make_backup=True)
            enc_state = "Plaintext" if self.doc.already_decrypted else "Encrypted"
            self.file_label_var.set(f"{self.doc.mode} ({enc_state})  •  {saved}")
            self.update_status(f"Saved to {saved.name} (backup created).")
            messagebox.showinfo("Saved", f"Save written to:\n{saved}\n\nA .bak backup was preserved.")
        except Exception as exc:
            messagebox.showerror("Save Error", str(exc))


def main() -> None:
    if os.name == "nt":
        try:
            import ctypes

            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass
    root = tk.Tk()
    Nioh2ModernApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()


from functools import wraps
import hashlib
from pathlib import Path

SHARP_AREAS = {'brook_official_Cover-001-1.png': {'rect': [0, 0, 1600, 1320], 'center': [0.5, 0.5], 'sha256': '03a59116dcf6a2a0146b6959007a6015fab0c751694531b4e9a46ac238c16ca0'}, 'brook_official_Cover-002-1.png': {'rect': [0, 0, 1600, 1320], 'center': [0.5, 0.5], 'sha256': '38482eb02ceaacf7e5e05bd1e0dddf50303a05781f553b752d5c2f0dfd6ab8c7'}, 'brook_official_Cover-003-0.png': {'rect': [0, 0, 1600, 1320], 'center': [0.5, 0.5], 'sha256': '659862b5c1f70af91e947c5fecb55549cc52efff20f782f597f7230b479f3748'}, 'brook_official_Cover-004-0.png': {'rect': [0, 0, 1600, 1320], 'center': [0.5, 0.5], 'sha256': '91f815ee9085129386f181366beafba102622a51d740331698a50a747976635a'}, 'brook_official_Cover-005-0.png': {'rect': [0, 0, 1600, 1320], 'center': [0.5, 0.5], 'sha256': '2fee6ecf1dfdae1c6d1e26c56ed0addaab219a2c19c682a394afd9288c19ae1d'}, 'brook_official_Cover-008-0.png': {'rect': [0, 0, 1600, 1320], 'center': [0.5, 0.5], 'sha256': 'a19b708ff9609bf6fd59456e6bba0f8ba75868583d3b4db9919aff68635089c3'}, 'brook_official_Cover-009-0.png': {'rect': [0, 0, 1600, 1320], 'center': [0.5, 0.5], 'sha256': '8a57d5b28242ff271d31282690705a9e0227b6d284288a02c834cbbff8108213'}, 'brook_official_Cover-010-0.png': {'rect': [0, 0, 1600, 1320], 'center': [0.5, 0.5], 'sha256': '6d395a08b39dc4c69d7175d3a84b1fe903b1373e3e6f86f716d06d2067b3dfbb'}, 'brook_official_Cover-011-0.png': {'rect': [0, 0, 1600, 1320], 'center': [0.5, 0.5], 'sha256': 'd6c00bc211a2ca2be00aae62bf472ac13cb2c0bec788a23a6136e9926d15f367'}, 'brook_official_Cover-012-0.png': {'rect': [0, 0, 1600, 1320], 'center': [0.5, 0.5], 'sha256': '53f4820b5db6bdc0511644419ff5ad4c5afb60233f4e82b21bcb0d5f6109ea92'}, 'brook_official_Cover-013-0.png': {'rect': [0, 0, 1600, 1320], 'center': [0.5, 0.5], 'sha256': '25391d273ec1bb920a3b2137685c7acf190c05a13d7920c7b84d38199d165f0f'}, 'brook_official_Cover-014-0.png': {'rect': [0, 0, 1600, 1320], 'center': [0.5, 0.5], 'sha256': '7f2abe9319930f6599fbc939d8e21bd91a4ad4a8752dfc6fa52369dd3ef597fb'}, 'brook_official_Cover-015-0.png': {'rect': [0, 0, 1600, 1320], 'center': [0.5, 0.5], 'sha256': 'a16b132a69955d6e75b7bcdd57a466c9b4ba01d6f7132ae25b24056a9bb29f1c'}, 'brook_official_Cover-017-0.png': {'rect': [0, 0, 1600, 1320], 'center': [0.5, 0.5], 'sha256': '7b64dc78c434bb57180c1fa8dc26c8597f44da1a5eabeda1b6fca9d8eb287951'}, 'brook_official_Cover-024-0.png': {'rect': [0, 0, 1600, 1320], 'center': [0.5, 0.5], 'sha256': 'bd7559935bfe16254078c9c153d8640d8b55fc0a57dd3e85e5220c280edc5801'}, 'brook_official_Cover-025-0.png': {'rect': [0, 0, 1600, 1320], 'center': [0.5, 0.5], 'sha256': '0583c21efdb2276c47b961a6c326462e7ce99aaf6ab6ad3c279eff61c767a5aa'}, 'brook_official_Cover-026-0.png': {'rect': [0, 0, 1600, 1320], 'center': [0.5, 0.5], 'sha256': 'd24a0fe27a8c17bf1e932da47333bde92a71af37971e704885c1b5bca552c4c2'}, 'brook_official_Cover-027-0.png': {'rect': [0, 0, 1600, 1320], 'center': [0.5, 0.5], 'sha256': '210145a0121ecbdbd1e186515313ed799a73e3eff361445784129a1c370a4d26'}, 'brook_official_Cover-028-0.png': {'rect': [0, 0, 1600, 1320], 'center': [0.5, 0.5], 'sha256': '26e8270ba3ae977aa950b5803bf5986fd4b20eeb76d2f4050ee00613d1a0fa47'}, 'brook_official_Cover-029-0.png': {'rect': [0, 0, 1600, 1320], 'center': [0.5, 0.5], 'sha256': 'da9cea73088f1d13247a09bc256ffc43d00467145536152cadf8e6d9e4d94265'}, 'brook_official_Cover-034-0.png': {'rect': [0, 0, 1600, 1320], 'center': [0.5, 0.5], 'sha256': '4de6039f7b216ddc4c7424410e49c7b4868efb88735d8c09f6703d45ec4dd0c6'}, 'brook_official_Cover-036-0.png': {'rect': [0, 0, 1600, 1320], 'center': [0.5, 0.5], 'sha256': '01c821ed7fc71d518dfbfc07fa600a25b615348e5bc0cab3d4121556ff74bf07'}, 'brook_official_Cover-038-0.png': {'rect': [0, 0, 1600, 1328], 'center': [0.5, 0.5], 'sha256': 'e966fce86df289e6da914fbb9f093e6d66f7ae77880bcdcc49b3d012a241782e'}, 'brook_official_Cover-039-0.png': {'rect': [0, 0, 1600, 1320], 'center': [0.5, 0.5], 'sha256': '06cfa2599af666d894ca5a750ddbe1e461df039658c0aa67e5ca64dedc2039d0'}, 'brook_official_Cover-043-0.png': {'rect': [0, 0, 1600, 1320], 'center': [0.5, 0.5], 'sha256': '3efa9fe322bfa4ea9f80b61caaef618d8a79c010233da8cf9e4a4a12ad59103c'}, 'brook_official_Cover-045-0.png': {'rect': [0, 0, 1600, 1320], 'center': [0.5, 0.5], 'sha256': '8cf2f9aae099ba51522989c760531b6d31fc19e670818573d817aea7855d2a4b'}, 'brook_official_Cover-048-0.png': {'rect': [0, 0, 1600, 1320], 'center': [0.5, 0.5], 'sha256': 'e6f33948ab97bc7ec803c0336a3b17bf8ef996956bcfd9ad79420c60bb1744f6'}, 'brook_official_Cover-050-0.png': {'rect': [0, 0, 1600, 1320], 'center': [0.5, 0.5], 'sha256': '1a9c52c8cb08f8f8d78fdbbc23e26c238879e35bddb629af9f8f393fb6a6fe23'}, 'brook_official_Cover-128-0.png': {'rect': [0, 0, 1600, 1320], 'center': [0.5, 0.5], 'sha256': 'd6305aa3e3a02c3b562562d132f2c4e17760ebfaaf5956745de374948838f02a'}, 'brook_official_Cover-200-0.png': {'rect': [0, 0, 1600, 1320], 'center': [0.5, 0.5], 'sha256': 'dca7073a43b3c79342b9f81994e63d27d76b5a7f40bdee211d5a54eba687641f'}, 'brook_official_Polish-Omen-1.png': {'rect': [0, 0, 1600, 1320], 'center': [0.5, 0.5], 'sha256': '2e8a165162820d049fde24713c1c41fccb9b94bb9331bc0942ef73bbfd06bb8b'}, 'brook_official_Polish-Omen-2.png': {'rect': [0, 0, 1600, 1340], 'center': [0.5, 0.5], 'sha256': 'ff5c10316817c78cf00b3acf4f85f562836bcd936937b5d47e57f8c9ef21a02f'}, 'brook_official_Polish-Omen-4.png': {'rect': [0, 0, 1600, 1320], 'center': [0.5, 0.5], 'sha256': '20c2b83db6bf1be5dbca69ccaf111c9d35293187409a16e6eca096bbf1b4eb9a'}, 'brook_official_Polish-Omen-5.png': {'rect': [0, 0, 1600, 1320], 'center': [0.5, 0.5], 'sha256': 'a3ff65f28c13e0fb9b07ed6519f1efd7c0926b79b590270cb466bc4428188d07'}, 'brook_official_Polish-Omen-6.png': {'rect': [0, 0, 1600, 1320], 'center': [0.5, 0.5], 'sha256': '270f56e55f65f3fcf727cb7e0d2abcad4f1327c52454ba52f9ff73ea1dd80ccd'}, 'brook_official_Cover-016-0.png': {'rect': [0, 180, 1600, 648], 'center': [0.58, 0.5], 'sha256': '0ac67535c12389b118e63ccdfb91b8fab2d4f278402dfb4f03285cbaddfe2a10'}, 'brook_official_Cover-037-0.png': {'rect': [0, 0, 1600, 1116], 'center': [0.65, 0.5], 'sha256': 'e4597841dea6a4b6fe49d15c1c5ccf5cd236f779f2463a87ce9e8aa1648bad9a'}}


def crop_box(size,target,center):
    w,h=size;tw,th=target
    scale=max(tw/w,th/h);cw,ch=tw/scale,th/scale
    x=max(0,min(w-cw,(w-cw)*center[0]));y=max(0,min(h-ch,(h-ch)*center[1]))
    return (round(x),round(y),round(cw),round(ch))


def frame(surface,name):
    row=SHARP_AREAS.get(name)
    if row is None or surface.get_size()!=(1600,1400):return surface


    path=Path('resources/menus')/name
    if hashlib.sha256(path.read_bytes()).hexdigest()!=row['sha256']:return surface
    import pygame
    sharp=surface.subsurface(pygame.Rect(row['rect']))
    box=pygame.Rect(crop_box(sharp.get_size(),surface.get_size(),row['center']))
    return pygame.transform.smoothscale(sharp.subsurface(box),surface.get_size())


def install(owner):
    if owner.__dict__.get('_ww_full_frame_menu',False):return
    original=owner.add_bgs
    @wraps(original)
    def add(self,backgrounds,*args,**kwargs):
        if 'mainmenu_bg' in backgrounds:
            backgrounds=dict(backgrounds)
            backgrounds['mainmenu_bg']=frame(backgrounds['mainmenu_bg'],getattr(self,'brook_menu_current',''))
        return original(self,backgrounds,*args,**kwargs)
    owner.add_bgs=add;owner._ww_full_frame_menu=True

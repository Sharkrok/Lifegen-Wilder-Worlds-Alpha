"""Human-readable native recovery values; widgets escape the resulting text."""
FIELDS={'mentor':'Mentor','apprentice':'Apprentices','current_apprentice':'Apprentices','mate':'Mates',
    'former_mentor':'Former mentors','former_apprentices':'Former apprentices','leader':'Leader','deputy':'Deputy',
    'medicine_cat':'Primary medicine cat','med_cat_list':'Medicine cats','med_cat_number':'Medicine cat count',
    'leader_lives':'Leader lives','just_died':'Recent deaths','to_grieve':'Pending grief','revives':'Revival count',
    'status':'Residence / rank','name_prefix':'Name prefix','name_suffix':'Name suffix','opacity':'Opacity',
    'prevent_fading':'Prevent fading','talked_to':'Talk used this turn','flirted':'Flirt used this turn',
    'insulted':'Insult used this turn','did_activity':'Activity used this turn','specsuffix_hidden':'Special suffix hidden'}
SCORES=('romance','like','respect','comfort','trust')
FIELDS.update(pelt_name='Coat pattern',pelt_color='Coat colour',pelt_length='Fur length',eye_colour='Eye colour',
    eye_colour2='Second eye colour',gender='Biological sex',gender_align='Gender identity',personality='Personality',
    inventory='Owned accessories',accessory='Worn accessories',scars='Scars',skin='Nose / skin colour')


def parts(path):return [p.replace('~1','/').replace('~0','~') for p in path.lstrip('/').split('/')]


def title(path,names):
    p=parts(path)
    if p[0]=='relationships':
        result=names(p[1])+' to '+names(p[2])
        return result+(' - '+p[3].replace('_',' ').title() if len(p)>3 else '')
    if p[0]=='actors':return names(p[1])+' - '+FIELDS.get(p[2],p[2].replace('_',' ').title())
    if p[0]=='cat':return FIELDS.get(p[1],p[1].replace('_',' ').title())
    if p[0]=='offices':return FIELDS.get(p[1],p[1].replace('_',' ').title())
    if p[0]=='retained':return 'Retained record - '+names(p[1])
    if p[0]=='retained_unresolved':return 'Retained relationship records'
    return ' - '.join(FIELDS.get(part,part.replace('_',' ').title()) for part in p)


def value(data,path,names,residences):
    p=parts(path);field=p[-1]
    if data is None:return 'Missing record' if p[0] in ('relationships','retained') else 'None'
    if p[0]=='relationships' and len(p)==3 and isinstance(data,dict):
        text=', '.join(k.title()+': '+str(data.get(k,0)) for k in SCORES)
        text+='\nMates: '+('Yes' if data.get('mates') else 'No')+' · Family: '+('Yes' if data.get('family') else 'No')
        logs=data.get('log',[])
        text+='\nHistory: '+str(len(logs))+' entries'
        if logs:text+='\nLatest: '+str(logs[-1])
        return text
    if field=='status' and isinstance(data,dict):
        rows=data.get('group_history',[])
        if not rows:return 'No recorded residence'
        last=rows[-1];return residences.get(last['group'],'Recorded residence')+' · '+str(last['rank'])
    if field in ('mentor','mate','apprentice','current_apprentice','former_mentor','former_apprentices',
        'leader','deputy','medicine_cat','med_cat_list','just_died','to_grieve'):
        values=data if isinstance(data,list) else [data]
        return ', '.join(names(v) for v in values) or 'None'
    if type(data) is bool:return 'Yes' if data else 'No'
    if field=='personality' and isinstance(data,dict):return str(data.get('trait','Unknown'))+'\nFacets: '+str(data.get('facets','Unknown'))
    if p[:2]==['conditions','permanent_condition'] and isinstance(data,dict):
        return '\n'.join(k.replace('_',' ').title()+': '+str(v) for k,v in data.items()) or 'No recorded details'
    if isinstance(data,list):return str(len(data))+' recorded entries'
    if isinstance(data,dict):return 'Recorded data retained'
    return str(data)


"""Native notification producer -> original popup consumer -> original answer, one native slot."""
import argparse
import json
import os
import sqlite3
from common import ROOT, WORK, BUNDLE, cl3, configure
from choices import Client, MODS, action_for, original_answer


def drain(core):
    rows=[]
    while True:
        batch=core.json('drain_events')
        if not batch:return rows
        rows.extend(batch)


def notification_call():
    source=MODS/'(3a) VP - EUI Compatibility Files/LUA/NotificationPanel.lua'
    # NotificationPanel is outside C7c's choice-context call catalog. Read its
    # actual ordinary-click call site, without inventing a catalog entry.
    rows=[(line,text.strip()) for line,text in enumerate(source.read_text(encoding='utf-8-sig').splitlines(),1)
          if text.strip()=='UI.ActivateNotification( Id )']
    assert rows,'Original NotificationPanel activation call is absent'
    line,call=rows[0]
    return call,dict(source=cl3.info(source),line=line,call=call)


def production_handler(core,popup):
    source=MODS/'(3a) VP - EUI Compatibility Files/LUA/CityView.lua'
    text=source.read_text(encoding='utf-8-sig')
    start=text.index('Events.SerialEventGameMessagePopup.Add(')
    body=text[start:text.index('Events.NotificationAdded.Add(',start)]
    fields={r['name']:r['value'] for r in popup['payload']}
    p=fields['kPopup']
    # This is the exact CL3 native payload, translated to the original client event's field names.
    values=dict(Type=p['eButtonPopupType'],Data1=p['iData1'],Data2=p['iData2'],Data3=p['iData3'],
                Option1=p['bOption1'],Option2=p['bOption2'],Data4=p['iFlags'],Data5=0,Text=p['szText'])
    setup='''CL9PopupAcks={};g_activePlayer=Players[0];g_finishedItems={};g_isAutoClose=true
      Events={SerialEventGameMessagePopup={Add=function(f) CL9ProductionPopup=f end},
        SerialEventGameMessagePopupProcessed={CallImmediate=function(t,r)
          CL9PopupAcks[#CL9PopupAcks+1]={event='Processed',type=t,result=r} end},
        SerialEventGameMessagePopupShown=function(p)
          CL9PopupAcks[#CL9PopupAcks+1]={event='Shown',type=p.Type} end}
    '''
    core.execute(setup+body)
    fields=','.join(k+'='+str(v).lower() if isinstance(v,(bool,int)) else k+'='+json.dumps(v) for k,v in values.items())
    value=core.execute('CL9ProductionPopup({'+fields+'});return {acks=CL9PopupAcks,city=UI.GetHeadSelectedCity():GetID(),up=UI.IsCityScreenUp()}',1)[0]
    assert value['city']==values['Data1'] and value['up']
    assert [r['event'] for r in value['acks']]==['Processed','Shown']
    return dict(source=cl3.info(source),handler_body=body,native_payload=popup,event_payload=values,readback=value,
                scope='Original unmodified popup handler body; client event bus records acknowledgements. Rendering is NOT RUN.')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--name',required=True);parser.add_argument('--case',required=True)
    args=parser.parse_args();configure();cl3.WORK=WORK/'snapshot-04'
    os.environ['CIV5_CL9_LAB_CASE']=args.case
    out=WORK/args.name;out.mkdir();save=WORK/'inputs/astra-cl0-20261010.Civ5Save'
    mods=out/'mods.json';cl3.write(mods,cl3.registry(save))
    report=dict(status='RUNNING',case=args.case,marked=True,input=cl3.info(save),harness=cl3.info(__file__),core=dict(commands=[],pending_dialogs=[]),
        binaries=[cl3.info(BUNDLE/n) for n in ('civ5host64.exe','civ5core64.dll','CvGameCore_Expansion2.dll','r1_lua.dll')])
    core=Client(BUNDLE,out)
    try:
        call,proof=notification_call()
        report['load']=core.open(out/'core',save,mods)
        report['pause']=core.json('begin_mandatory_choice')
        assert report['pause']['decision_kind']=='mandatory_choice'
        report['initial_events']=drain(core)
        lookup=core.execute('return Players[0]:GetEndTurnBlockingNotificationIndex()',1)[0]
        assert lookup>=0,'Native blocker has no notification lookup'
        report['activation_source']=proof
        reply,error=core.answer('Id='+str(lookup)+';'+call)
        assert reply and reply['status']=='ok',error or reply
        report['activation']=reply
        report['producer_events']=drain(core)
        popups=[r for r in report['producer_events'] if r['name']=='ui.AddPopup']
        assert popups,'Notification did not produce an AddPopup event'
        report['popups']=popups
        before=core.json('observe')
        reply,error=core.answer('UI.RemoveNotification('+str(lookup)+')')
        assert reply and reply['status']=='rejected',error or reply
        assert core.json('observe')==before
        report['dismiss_refusal']=reply
        if args.case=='production':report['consumer']=production_handler(core,popups[0])
        legal=core.json('legal_commands');action=action_for(args.case,legal,core.json('observe'))
        assert action,'No native answer for '+args.case
        db=sqlite3.connect((cl3.WORK/'modded.db').as_uri()+'?mode=ro',uri=True)
        try:source,report['answer_source']=original_answer(action,db,args.case)
        finally:db.close()
        reply,error=core.answer(source);assert reply and reply['status']=='ok',error or reply
        report['answer']=reply
        requests=[json.loads(line) for line in (out/'core/core_requests.jsonl').read_text().splitlines()]
        assert len(requests)==(4 if args.case=='production' else 3)
        assert requests[-1]['request']==action['request']
        for row in requests:report['core']['commands'].append(dict(kind=row['request'].split()[6],**row))
        report['core']['final_suffix']=f'step_{reply["id"]}'
        cl3.boundary(out/'core',report['core']['final_suffix'],core.json('observe'))
        core.close()
        report['host']=cl3.replay(BUNDLE/'civ5host64.exe',out,save,mods,report['core'])
        report['status']='PASS'
    except Exception as error:
        report.update(status='FAIL',error=str(error));raise
    finally:
        core.close();report['input_after']=cl3.info(save);cl3.write(out/'run.json',report)


if __name__=='__main__':main()

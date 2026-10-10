"""Synthetic inputs only; no installed game, engine, or asset dependency."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

import ui_catalog as catalog


class LuaLexingTests(unittest.TestCase):
    def refs(self, source):
        tokens = catalog.lex(source)
        return tokens, catalog.chains(tokens, catalog.pairs_for(tokens))

    def test_comments_strings_and_multiline_calls(self):
        tokens, refs = self.refs('''-- UI.NotACall(1)
--[=[ Controls.Bad:SetText("ignored") ]=]
local text = [==[ UI.AlsoNotACall() ]==]
UI.Real(1, "x,y", {a=1,b=2}, function(a,b) if a then print(b) end end)
Controls.Title:SetText("ok")
include "Helper"
''')
        calls = {r['name']: r for r in refs if r['call']}
        self.assertEqual(set(calls), {'UI.Real','print','Controls.Title:SetText','include'})
        self.assertEqual(len(calls['UI.Real']['args']), 4)
        self.assertEqual(calls['UI.Real']['line'], 4)
        self.assertEqual(tokens[calls['include']['args'][0][0]].value, 'Helper')

    def test_literal_index_and_chained_return(self):
        _, refs = self.refs('UI["GetValue"](); Players[id]:GetName(); UI.GetControl():SetHide(false)')
        self.assertEqual([r['name'] for r in refs if r['call']],
                         ['UI.GetValue','Players[*]:GetName','UI.GetControl','UI.GetControl():SetHide'])

    def test_utf_and_physical_newlines(self):
        text, encoding = catalog.decode(b'-- a\r\r\nUI.Go()\r\n')
        self.assertEqual(text, '-- a\nUI.Go()\n')
        _, refs = self.refs(text)
        self.assertEqual(next(r['line'] for r in refs if r['call']), 2)
        self.assertEqual(catalog.decode('hello'.encode('utf-16'))[0], 'hello')

    def test_unterminated_input_is_not_silently_accepted(self):
        with self.assertRaises(ValueError):
            catalog.lex('UI.Text("unterminated)')

    def test_only_final_unparenthesized_calls_expand(self):
        tokens,refs=self.refs('UI.Go(f(), f()+g(), (f()), ..., {x=1})')
        ref=next(r for r in refs if r['name']=='UI.Go')
        pairs=catalog.pairs_for(tokens)
        self.assertEqual([catalog.expands_last(tokens,pairs,a) for a in ref['args']],
                         [True,False,False,True,False])

    def test_delimiter_strings_do_not_change_arity(self):
        _,refs=self.refs('UI.Label(",", [[,]], "end", "function", "(", ")")')
        call=next(r for r in refs if r['name']=='UI.Label')
        self.assertEqual(len(call['args']),6)

    def test_escaped_backslash_in_resource_name_is_a_single_separator(self):
        tokens,refs=self.refs(r'UI.Texture("Art\\Icon.dds")')
        call=next(r for r in refs if r['name']=='UI.Texture')
        self.assertEqual(tokens[call['args'][0][0]].value,r'Art\Icon.dds')

    def test_cpp_registration_locations_and_function_boundaries(self):
        source='''// Method(NotRegistered);

Method(HasNoObject);
int CvLuaGame::lHasNoObject(lua_State* L) { const char* s="http://example/{"; return 0; }
void DifferentHelper() { CvLuaCity::Push(L, city); }
'''
        registry=catalog.gamecore({'vp-src:Lua/CvLuaGame.cpp':{'root':'vp-src','path':'Lua/CvLuaGame.cpp','text':source}})
        self.assertNotIn('Game.NotRegistered',registry)
        self.assertEqual(registry['Game.HasNoObject']['evidence'][0]['line'],3)
        self.assertNotIn('pushed_object_classes',registry['Game.HasNoObject'])


class CatalogTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='.ui-catalog-test-',dir=Path(__file__).resolve().parent)
        self.base = Path(self.temp.name)
        self.assertTrue(self.base.resolve().is_relative_to(Path(__file__).resolve().parent))
        self.ui = self.base/'ui'
        self.vp = self.base/'vp'
        self.ui.mkdir()
        self.vp.mkdir()
        (self.ui/'Menu.lua').write_text('''include("Common")
local Set = UI.SetMode
local title = Controls.Title
function Show(hidden, initial) title:SetHide(hidden) end
function Input(message, key, flags) return message == KeyEvents.KeyDown end
ContextPtr:SetShowHideHandler(Show)
ContextPtr:SetInputHandler(Input)
Set(2)
UI.SetMode(3)
Controls.Title:SetText("Hello")
Events.Ready.Add(Show)
Events.Ready(3, false)
LuaEvents.Custom("x")
Game.FromDLL()
Game.FromHost()
local player = Players[0]
player:GetName()
Helper()
print("UI.Hidden()")
''',encoding='utf-8')
        (self.ui/'Common.lua').write_text('function Helper() return 1 end\n',encoding='utf-8')
        (self.ui/'Menu.xml').write_text('''<Context Name="Menu" Font="Example12">
<Include File="Common.xml"/>
<Label ID="Title" Anchor="C,T" Offset="0,2" Size="50%,Full" Text="TXT_KEY_HELLO"/>
<Button ID="Go" Texture="example.dds" Style="Action"/>
<LuaContext FileName="Next" Hidden="1"/>
</Context>''',encoding='utf-8')
        (self.ui/'Styles.xml').write_text('<StyleSheet><Action Texture="button.dds"/></StyleSheet>',encoding='utf-8')
        (self.vp/'CvLuaGame.cpp').write_text('''void RegisterMembers() {
Method(FromDLL);
// Method(NotRegistered);
}''',encoding='utf-8')
        (self.vp/'CvLuaPlayer.cpp').write_text('void PushMethods(){\nMethod(GetName);\n}',encoding='utf-8')
        self.roots = {'game-ui':str(self.ui),'vp-src':str(self.vp)}

    def tearDown(self):
        self.temp.cleanup()

    def build(self, name='out'):
        manifest = catalog.discover(self.roots)
        corpus = catalog.load_corpus(manifest,self.roots)
        out = self.base/name
        api,xml = catalog.build(corpus,manifest,out)
        entries = [r for s in api['entries'] for r in json.loads((out/s['path']).read_text(encoding='utf-8'))]
        return out,api,xml,{e['name']:e for e in entries}

    def test_ownership_aliases_arities_and_event_handlers(self):
        _,api,_,entries = self.build()
        self.assertNotIn('Game.FromDLL',entries)
        self.assertNotIn('Player:GetName',entries)
        self.assertNotIn('Helper',entries)
        self.assertIn('Game.FromHost',entries)
        self.assertEqual(entries['UI.SetMode']['call_site_count'],2)
        event=entries['Events.Ready']
        self.assertEqual(event['kind'],'event')
        self.assertEqual(event['operations'],{'Add':1,'fire':1})
        self.assertEqual(event['handlers'][0]['parameters'],['hidden','initial'])
        self.assertEqual(entries['LuaEvents.Custom']['provider'],'Lua-to-Lua')
        self.assertEqual(entries['Controls.*:SetHide']['call_site_count'],1)
        self.assertTrue(entries['Controls.*:SetText']['arity_patterns'][0]['implicit_self'])
        self.assertEqual(entries['print']['provider'],'Lua runtime')

    def test_xml_types_resource_names_and_methods(self):
        out,_,xml,_=self.build()
        types={r['name']:r for s in xml['control_types'] for r in json.loads((out/s['path']).read_text(encoding='utf-8'))}
        self.assertIn('Label',types)
        self.assertNotIn('Action',types)
        self.assertIn('tuple(percentage,layout-keyword)',types['Label']['attributes']['Size']['grammars'])
        self.assertEqual({m['name'] for m in types['Label']['lua_methods']},{'SetText','SetHide'})
        resources=[r for s in xml['resource_names'] for r in json.loads((out/s['path']).read_text(encoding='utf-8'))]
        self.assertIn(('textures','example.dds'),{(r['category'],r['name']) for r in resources})
        self.assertEqual(xml['counts']['strict_xml_diagnostics'],0)

    def test_manifest_drift_and_path_traversal_are_rejected(self):
        manifest=catalog.discover(self.roots)
        (self.ui/'Menu.lua').write_text('changed',encoding='utf-8')
        with self.assertRaisesRegex(ValueError,'manifest mismatch'):
            catalog.load_corpus(manifest,self.roots)
        manifest['files'][0]['path']='../escape'
        with self.assertRaisesRegex(ValueError,'unsafe manifest path'):
            catalog.load_corpus(manifest,self.roots)

    def test_outputs_cannot_be_written_into_corpus(self):
        before={p.name:p.read_bytes() for p in self.ui.iterdir()}
        manifest=catalog.discover(self.roots)
        corpus=catalog.load_corpus(manifest,self.roots)
        with self.assertRaisesRegex(ValueError,'read-only corpus'):
            catalog.build(corpus,manifest,self.ui/'generated')
        self.assertEqual({p.name:p.read_bytes() for p in self.ui.iterdir()},before)

    def test_repeat_build_is_byte_deterministic_and_bounded(self):
        a,*_=self.build('a')
        b,*_=self.build('b')
        self.assertEqual({p.name:p.read_bytes() for p in a.iterdir()},
                         {p.name:p.read_bytes() for p in b.iterdir()})
        self.assertTrue(all(p.stat().st_size<=1_048_576 for p in a.iterdir()))

    def test_shards_keep_all_rows(self):
        out=self.base/'parts'
        out.mkdir()
        rows=[{'name':str(i),'data':'x'*10000} for i in range(200)]
        parts=catalog.shards(out,'test',rows)
        self.assertGreater(len(parts),1)
        self.assertEqual([r for p in parts for r in json.loads((out/p['path']).read_text())],rows)
        for p in parts:
            data=(out/p['path']).read_bytes()
            self.assertEqual(hashlib.sha256(data).hexdigest(),p['sha256'])

    def test_gamecore_colon_calls_and_returned_object_are_references(self):
        with (self.vp/'CvLuaGame.cpp').open('a') as f:
            f.write('\nMethod(GetCity);\nint CvLuaGame::lGetCity(lua_State* L) { CvLuaCity::Push(L, city); return 1; }\n')
        (self.vp/'CvLuaCity.cpp').write_text('void Methods(){\nMethod(GetName);\n}',encoding='utf-8')
        with (self.ui/'Menu.lua').open('a') as f:
            f.write('Game:FromDLL(); Game.GetCity():GetName()\n')
        _,_,_,entries=self.build()
        self.assertNotIn('Game:FromDLL',entries)
        self.assertNotIn('Game.GetCity():GetName',entries)
        self.assertNotIn('City:GetName',entries)

    def test_database_backed_gamecore_enums_are_not_exe_fields(self):
        (self.vp/'CvLuaEnums.cpp').write_text('''void Register() {
EnumStart(L, "NoticeTypes");
pRegisterEnumUInt(L, item->GetType(), item->GetHash());
EnumEnd(L);
EnumStart(L, "OrderKinds");
RegisterDynamicEnums(L, "Orders", "ID", "Type", "NUM_ORDERS");
EnumEnd(L);
}''',encoding='utf-8')
        with (self.ui/'Menu.lua').open('a') as f:
            f.write('UI.SetMode(NoticeTypes.DYNAMIC_NOTICE); UI.SetMode(OrderKinds.MOVE)\n')
        _,_,_,entries=self.build()
        self.assertNotIn('NoticeTypes.DYNAMIC_NOTICE',entries)
        self.assertNotIn('OrderKinds.MOVE',entries)

    def test_lua_override_does_not_hide_a_native_namespace_candidate(self):
        (self.ui/'Override.lua').write_text('function UI.SetMode(value) return value end\n',encoding='utf-8')
        _,_,_,entries=self.build()
        self.assertIn('UI.SetMode',entries)
        self.assertEqual(entries['UI.SetMode']['provider_confidence'],'UNKNOWN')
        self.assertEqual(entries['UI.SetMode']['lua_definition_candidates'][0]['file'],'game-ui:Override.lua')

    def test_named_instance_only_methods_and_return_receiver(self):
        (self.ui/'Extra.xml').write_text('''<Context><Instance Name="Row"><WorldAnchor ID="Position"/><Label ID="Title"/></Instance><PullDown ID="Choices"/></Context>''',encoding='utf-8')
        (self.ui/'Extra.lua').write_text('''local manager = InstanceManager:new("Row", "Position", Controls.Root)
local row = manager:GetInstance()
row.Position:SetWorldPosition({x=1,y=2,z=3})
Controls.Choices:GetButton():SetText("x")
''',encoding='utf-8')
        out,_,xml,entries=self.build()
        self.assertIn('Controls.*:SetWorldPosition',entries)
        self.assertEqual(entries['Controls.*:SetWorldPosition']['confidence'],'DERIVED')
        types={r['name']:r for s in xml['control_types'] for r in json.loads((out/s['path']).read_text(encoding='utf-8'))}
        self.assertEqual([m['name'] for m in types['WorldAnchor']['lua_methods']],['SetWorldPosition'])
        self.assertNotIn('SetText',[m['name'] for m in types['PullDown']['lua_methods']])

    def test_ambiguous_alias_is_not_a_proved_namespace_receiver(self):
        (self.ui/'Shadow.lua').write_text('''local value = UI.Factory()
function Handler(value) value:Invoke() end
''',encoding='utf-8')
        _,_,_,entries=self.build()
        self.assertNotIn('UI.Factory():Invoke',entries)
        self.assertEqual(entries['<unresolved receiver>:Invoke']['confidence'],'UNKNOWN')

    def test_guard_expression_and_table_key_are_not_alias_assignments(self):
        (self.ui/'Guard.lua').write_text('''local available = Game.GetReligionName
local who = available and Players[0]
who:GetName()
local data = { unrelated = UI.Wrong }
unrelated:Invoke()
''',encoding='utf-8')
        _,_,_,entries=self.build()
        self.assertNotIn('Game.GetReligionName:GetName',entries)
        self.assertNotIn('UI.Wrong:Invoke',entries)

    def test_duplicate_xml_attributes_are_visible_and_counted(self):
        (self.ui/'Invalid.xml').write_text('<Context><Label ID="One" Offset="1,2" Offset="3,4"/></Context>',encoding='utf-8')
        out,_,xml,_=self.build()
        types={r['name']:r for s in xml['control_types'] for r in json.loads((out/s['path']).read_text(encoding='utf-8'))}
        self.assertEqual(types['Label']['attributes']['Offset']['frequency'],3)
        self.assertTrue(any('duplicate attributes' in d['issue'] for d in xml['diagnostics']))

    def test_header_only_xml_is_an_explicit_loader_gap(self):
        (self.ui/'Blank.xml').write_text('<?xml version="1.0"?>\n',encoding='utf-8')
        _,_,xml,_=self.build()
        self.assertEqual(xml['counts']['rootless_documents'],1)
        self.assertEqual(xml['rootless_documents'][0]['file'],'game-ui:Blank.xml')
        self.assertTrue(any('no element found' in d.get('detail','') for d in xml['diagnostics']))


if __name__ == '__main__':
    unittest.main()

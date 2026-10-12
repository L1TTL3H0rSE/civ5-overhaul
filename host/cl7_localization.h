// Bounded en_US number/choice grammar reached by the hashed owner UI corpus.
static double cl7Numeric(const Localization::ParameterArgument& arg) {
    switch(arg.m_type) {
    case Localization::ParameterArgument::ARGTYPE_INT: return arg.m_value.i;
    case Localization::ParameterArgument::ARGTYPE_INT64: return (double)arg.m_value.i64;
    case Localization::ParameterArgument::ARGTYPE_FLOAT: return arg.m_value.f;
    case Localization::ParameterArgument::ARGTYPE_DOUBLE: return arg.m_value.d;
    default: r1_unsupported("Localization::number.argument_type");
    }
}
static std::string cl7Literal(const std::string& pattern) {
    std::string result; bool quoted=false;
    for(size_t i=0;i<pattern.size();++i) {
        char c=pattern[i];
        if(c=='\'') {
            if(i+1<pattern.size() && pattern[i+1]=='\'') { result+='\''; ++i; }
            else quoted=!quoted;
        } else {
            if(!quoted && c!='+' && c!='-' && c!='(' && c!=')' && c!=' ') r1_unsupported("Localization::number.literal",r1_quote(pattern.c_str()).c_str());
            result+=c;
        }
    }
    if(quoted) r1_unsupported("Localization::number.quote");
    return result;
}
static std::string cl7Number(const Localization::ParameterArgument& arg,std::string pattern,bool raw=false) {
    bool integer=arg.m_type==Localization::ParameterArgument::ARGTYPE_INT || arg.m_type==Localization::ParameterArgument::ARGTYPE_INT64;
    double value=cl7Numeric(arg);
    if(!integer && !_finite(value)) r1_unsupported("Localization::number.nonfinite");
    bool negative=integer?(arg.m_type==Localization::ParameterArgument::ARGTYPE_INT?arg.m_value.i<0:arg.m_value.i64<0):_copysign(1.0,value)<0;
    if(pattern.size()>3 && pattern.substr(0,2)=="\\\"" && pattern.substr(pattern.size()-2)=="\\\"") pattern=pattern.substr(2,pattern.size()-4);
    if(pattern.size()>1 && pattern[0]=='"' && pattern[pattern.size()-1]=='"') pattern=pattern.substr(1,pattern.size()-2);
    if(pattern.empty()) pattern=raw?"#":"#,##0.###";
    bool quoted=false; size_t separator=std::string::npos;
    for(size_t i=0;i<pattern.size();++i) {
        if(pattern[i]=='\'') quoted=!quoted;
        else if(pattern[i]==';' && !quoted) { if(separator!=std::string::npos) r1_unsupported("Localization::number.subpatterns"); separator=i; }
    }
    if(quoted) r1_unsupported("Localization::number.quote");
    bool explicitNegative=negative && separator!=std::string::npos;
    std::string selected=explicitNegative?pattern.substr(separator+1):pattern.substr(0,separator);
    size_t begin=std::string::npos,end=std::string::npos; quoted=false;
    for(size_t i=0;i<selected.size();++i) {
        if(selected[i]=='\'') quoted=!quoted;
        else if(!quoted && (selected[i]=='#' || selected[i]=='0')) { begin=i; break; }
    }
    if(begin==std::string::npos) r1_unsupported("Localization::number.digits");
    end=selected.find_first_not_of("#0,.",begin); if(end==std::string::npos) end=selected.size();
    std::string digits=selected.substr(begin,end-begin); size_t dot=digits.find('.');
    if(dot!=std::string::npos && digits.find('.',dot+1)!=std::string::npos) r1_unsupported("Localization::number.decimal");
    std::string whole=digits.substr(0,dot),fraction=dot==std::string::npos?"":digits.substr(dot+1);
    int minimum=0; for(size_t i=0;i<fraction.size();++i) { if(fraction[i]=='0') ++minimum; else if(fraction[i]!='#') r1_unsupported("Localization::number.fraction"); }
    if(fraction.size()>9) r1_unsupported("Localization::number.precision");
    size_t comma=whole.rfind(',');
    if(comma!=std::string::npos && whole.size()-comma-1!=3) r1_unsupported("Localization::number.grouping");
    std::string number;
    if(integer) {
        char buffer[48]; sprintf(buffer,"%I64d",arg.m_type==Localization::ParameterArgument::ARGTYPE_INT?(__int64)arg.m_value.i:arg.m_value.i64);
        number=buffer; if(negative) number.erase(0,1);
        if(minimum) number+='.'+std::string(minimum,'0');
    } else {
        std::ostringstream out; out.imbue(std::locale::classic());
        if(raw) out << std::setprecision(arg.m_type==Localization::ParameterArgument::ARGTYPE_FLOAT?9:17) << (negative?-value:value);
        else out << std::fixed << std::setprecision((int)fraction.size()) << (negative?-value:value);
        number=out.str();
        if(!raw && number.find('.')!=std::string::npos) {
            while(number.size()-number.find('.')-1>(size_t)minimum && number[number.size()-1]=='0') number.erase(number.size()-1);
            if(number[number.size()-1]=='.') number.erase(number.size()-1);
        }
    }
    size_t decimal=number.find('.'); if(decimal==std::string::npos) decimal=number.size();
    size_t minDigits=std::count(whole.begin(),whole.end(),'0');
    if(decimal<minDigits) { number.insert(0,minDigits-decimal,'0'); decimal=minDigits; }
    if(comma!=std::string::npos) for(int i=(int)decimal-3;i>0;i-=3) number.insert(i,",");
    return (negative && !explicitNegative?"-":"")+cl7Literal(selected.substr(0,begin))+number+cl7Literal(selected.substr(end));
}
static std::string cl7Choice(const Localization::ParameterArgument& arg,const std::string& transform) {
    bool gender=transform.compare(0,7,"gender ")==0;
    if(gender && arg.m_type!=Localization::ParameterArgument::ARGTYPE_STRING) r1_unsupported("Localization::gender.argument_type");
    std::string choices=transform.substr(7),fallback,pluralFallback; bool hasFallback=false,hasPluralFallback=false;
    int depth=0; size_t start=0;
    for(size_t i=0;i<choices.size();++i) {
        if(choices[i]=='{') ++depth; else if(choices[i]=='}') --depth;
        if(depth<0) r1_unsupported("Localization::choice.braces");
        if(choices[i]!=';' || depth) continue;
        std::string branch=choices.substr(start,i-start); start=i+1; size_t question=branch.find('?');
        if(question==std::string::npos) r1_unsupported("Localization::choice.branch");
        std::string selector=trimText(branch.substr(0,question)),text=branch.substr(question+1);
        if(selector=="other") { fallback=text; hasFallback=true; continue; }
        bool match=false;
        if(gender) match=arg.m_str->HasFormByGender(selector.c_str(),selector.size(),0);
        else {
            if(selector.empty() || selector.find_first_not_of("0123456789")!=std::string::npos) r1_unsupported("Localization::plural.selector");
            unsigned long n=strtoul(selector.c_str(),NULL,10);
            match=arg.m_type==Localization::ParameterArgument::ARGTYPE_STRING?arg.m_str->GetPlurality()==n:cl7Numeric(arg)==n;
            if(n==2) { pluralFallback=text; hasPluralFallback=true; }
        }
        if(match) return text;
    }
    if(depth || !trimText(choices.substr(start)).empty()) r1_unsupported("Localization::choice.delimiter");
    if(hasFallback) return fallback;
    // Existing en_US 1/2 grammatical templates use form 2 for all nonsingular numbers.
    if(!gender && hasPluralFallback && arg.m_type!=Localization::ParameterArgument::ARGTYPE_STRING && cl7Numeric(arg)!=1) return pluralFallback;
    return "";
}

import React from 'react';
import { Link } from 'react-router-dom';
import { Button } from '../../components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../../components/ui/card';
import { Accordion, AccordionContent, AccordionItem, AccordionTrigger } from '../../components/ui/accordion';
import { 
  Award, BookOpen, Building2, Calendar, CheckCircle, FileText, 
  Phone, Mail, MapPin, Clock, QrCode, Shield, Users, ArrowRight,
  GraduationCap, BadgeCheck, FileSearch, Globe
} from 'lucide-react';

const Home = () => {
  const competencyClasses = [
    { name: 'Gas Engineer', examFee: 'RM 150', regFee: 'RM 150', requirements: 'Degree + PE + 2 years experience' },
    { name: 'Gas Engineer Supervisor', examFee: 'RM 100', regFee: 'RM 100', requirements: 'Degree/Diploma + 2 years experience' },
    { name: 'Gas Fitter Class I', examFee: 'RM 50', regFee: 'RM 50', requirements: '2 years as Class II' },
    { name: 'Gas Fitter Class II', examFee: 'RM 50', regFee: 'RM 50', requirements: '2 years as Class III' },
    { name: 'Gas Fitter Class III', examFee: 'RM 50', regFee: 'RM 50', requirements: '1 year experience' },
  ];

  const accreditedInstitutions = [
    { name: 'GASTEG UTM', phone: '07-5535653', location: 'Johor Bahru' },
    { name: 'IKM Johor', phone: '07-2361129', location: 'Johor' },
  ];

  return (
    <div className="min-h-screen bg-white">
      {/* Header */}
      <header className="glass-header">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <Link to="/" className="flex items-center gap-3">
            <div className="w-10 h-10 bg-primary-900 rounded-lg flex items-center justify-center">
              <span className="text-white font-heading font-bold text-lg">ST</span>
            </div>
            <div className="hidden sm:block">
              <p className="font-heading font-bold text-primary-900 text-sm leading-tight">Suruhanjaya Tenaga</p>
              <p className="text-xs text-neutral-500">Energy Commission</p>
            </div>
          </Link>
          
          <nav className="hidden md:flex items-center gap-6">
            <a href="#guidelines" className="text-sm text-neutral-600 hover:text-primary-900">Guidelines</a>
            <a href="#fees" className="text-sm text-neutral-600 hover:text-primary-900">Fees</a>
            <a href="#institutions" className="text-sm text-neutral-600 hover:text-primary-900">Institutions</a>
            <Link to="/verify" className="text-sm text-neutral-600 hover:text-primary-900">Verify Certificate</Link>
          </nav>

          <div className="flex items-center gap-3">
            <Link to="/login">
              <Button variant="ghost" data-testid="login-btn">Sign In</Button>
            </Link>
            <Link to="/register">
              <Button className="bg-primary-900 hover:bg-primary-800" data-testid="register-btn">Register</Button>
            </Link>
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <section className="relative overflow-hidden">
        <div 
          className="absolute inset-0 bg-cover bg-center"
          style={{ backgroundImage: 'url(https://images.unsplash.com/photo-1596395491836-52690fcac41b?crop=entropy&cs=srgb&fm=jpg&q=85)' }}
        >
          <div className="absolute inset-0 bg-gradient-to-r from-primary-950/95 to-primary-900/80" />
        </div>
        
        <div className="relative max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-24 lg:py-32">
          <div className="grid lg:grid-cols-2 gap-12 items-center">
            <div>
              <p className="overline text-primary-300 mb-4">OFFICIAL PORTAL</p>
              <h1 className="heading-hero text-white mb-6">
                Gas Competency Certification System
              </h1>
              <p className="text-lg text-white/80 mb-8 max-w-xl">
                Register, apply, and obtain your gas competency certification under the 
                Gas Supply Regulations 1997. Secure, efficient, and fully digital.
              </p>
              <div className="flex flex-wrap gap-4">
                <Link to="/register">
                  <Button size="lg" className="bg-white text-primary-900 hover:bg-neutral-100" data-testid="hero-register-btn">
                    Apply for Certification
                    <ArrowRight className="ml-2 h-4 w-4" />
                  </Button>
                </Link>
                <Link to="/fcc/register">
                  <Button size="lg" variant="outline" className="border-secondary-400 bg-secondary-500 text-white hover:bg-secondary-600" data-testid="hero-fcc-btn">
                    <Globe className="mr-2 h-4 w-4" />
                    Foreign Competency Conversion
                  </Button>
                </Link>
                <Link to="/institution/register">
                  <Button size="lg" variant="outline" className="border-white text-white hover:bg-white/10" data-testid="hero-institution-btn">
                    <Building2 className="mr-2 h-4 w-4" />
                    Register Institution
                  </Button>
                </Link>
              </div>
              <div className="mt-4">
                <Link to="/verify">
                  <Button size="sm" variant="link" className="text-white/80 hover:text-white p-0" data-testid="hero-verify-btn">
                    <QrCode className="mr-2 h-4 w-4" />
                    Verify Certificate
                  </Button>
                </Link>
              </div>
            </div>

            {/* Quick Stats */}
            <div className="grid grid-cols-2 gap-4">
              <Card className="bg-white/10 backdrop-blur border-white/20">
                <CardContent className="p-6">
                  <Users className="h-8 w-8 text-primary-300 mb-3" />
                  <p className="text-3xl font-heading font-bold text-white">5,000+</p>
                  <p className="text-sm text-white/70">Certified Professionals</p>
                </CardContent>
              </Card>
              <Card className="bg-white/10 backdrop-blur border-white/20">
                <CardContent className="p-6">
                  <Building2 className="h-8 w-8 text-primary-300 mb-3" />
                  <p className="text-3xl font-heading font-bold text-white">50+</p>
                  <p className="text-sm text-white/70">Accredited Institutions</p>
                </CardContent>
              </Card>
              <Card className="bg-white/10 backdrop-blur border-white/20">
                <CardContent className="p-6">
                  <Award className="h-8 w-8 text-secondary-400 mb-3" />
                  <p className="text-3xl font-heading font-bold text-white">12mo</p>
                  <p className="text-sm text-white/70">Certificate Validity</p>
                </CardContent>
              </Card>
              <Card className="bg-white/10 backdrop-blur border-white/20">
                <CardContent className="p-6">
                  <Shield className="h-8 w-8 text-secondary-400 mb-3" />
                  <p className="text-3xl font-heading font-bold text-white">100%</p>
                  <p className="text-sm text-white/70">QR Verified</p>
                </CardContent>
              </Card>
            </div>
          </div>
        </div>
      </section>

      {/* How It Works */}
      <section className="py-20 bg-neutral-50" id="guidelines">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center mb-12">
            <p className="overline text-primary-900 mb-2">CERTIFICATION PROCESS</p>
            <h2 className="heading-section text-neutral-900">How It Works</h2>
          </div>

          <div className="grid md:grid-cols-4 gap-6">
            {[
              { icon: FileText, title: 'Apply', desc: 'Submit your application with required documents' },
              { icon: Calendar, title: 'Book Exam', desc: 'Select your preferred exam date and venue' },
              { icon: GraduationCap, title: 'Take Exam', desc: 'Written exam followed by interview' },
              { icon: BadgeCheck, title: 'Get Certified', desc: 'Receive your digital certificate with QR' },
            ].map((step, i) => (
              <Card key={i} className="text-center dashboard-card">
                <CardContent className="pt-8 pb-6 px-6">
                  <div className="w-14 h-14 bg-primary-100 rounded-full flex items-center justify-center mx-auto mb-4">
                    <step.icon className="h-7 w-7 text-primary-900" />
                  </div>
                  <div className="w-8 h-8 bg-primary-900 text-white rounded-full flex items-center justify-center mx-auto mb-3 text-sm font-bold">
                    {i + 1}
                  </div>
                  <h3 className="font-heading font-semibold text-lg mb-2">{step.title}</h3>
                  <p className="text-sm text-neutral-600">{step.desc}</p>
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      </section>

      {/* Competency Classes & Fees */}
      <section className="py-20" id="fees">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center mb-12">
            <p className="overline text-primary-900 mb-2">GAS SUPPLY REGULATIONS 1997</p>
            <h2 className="heading-section text-neutral-900">Competency Classes & Fees</h2>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full border-collapse">
              <thead>
                <tr className="bg-primary-900 text-white">
                  <th className="text-left p-4 font-heading">Class</th>
                  <th className="text-left p-4 font-heading">Requirements</th>
                  <th className="text-center p-4 font-heading">Exam Fee</th>
                  <th className="text-center p-4 font-heading">Registration Fee</th>
                </tr>
              </thead>
              <tbody>
                {competencyClasses.map((cls, i) => (
                  <tr key={i} className={i % 2 === 0 ? 'bg-white' : 'bg-neutral-50'}>
                    <td className="p-4 font-semibold">{cls.name}</td>
                    <td className="p-4 text-neutral-600">{cls.requirements}</td>
                    <td className="p-4 text-center font-mono">{cls.examFee}</td>
                    <td className="p-4 text-center font-mono">{cls.regFee}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="mt-8 p-4 bg-secondary-50 border border-secondary-200 rounded-lg">
            <div className="flex items-start gap-3">
              <CheckCircle className="h-5 w-5 text-secondary-700 mt-0.5" />
              <div>
                <p className="font-semibold text-secondary-900">Certificate Validity</p>
                <p className="text-sm text-secondary-700">All certificates are valid for 12 months. Renewal must be done 2 months before expiry.</p>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Guidelines Accordion */}
      <section className="py-20 bg-neutral-50">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center mb-12">
            <p className="overline text-primary-900 mb-2">INFORMATION</p>
            <h2 className="heading-section text-neutral-900">Guidelines & Requirements</h2>
          </div>

          <Accordion type="single" collapsible className="space-y-4">
            <AccordionItem value="exam-process" className="bg-white border rounded-lg px-6">
              <AccordionTrigger className="font-heading font-semibold">
                <div className="flex items-center gap-3">
                  <BookOpen className="h-5 w-5 text-primary-900" />
                  Examination Process
                </div>
              </AccordionTrigger>
              <AccordionContent className="text-neutral-600 pb-4">
                <ul className="space-y-2">
                  <li className="flex items-start gap-2"><CheckCircle className="h-4 w-4 text-secondary-600 mt-1" /> Submit application with required documents</li>
                  <li className="flex items-start gap-2"><CheckCircle className="h-4 w-4 text-secondary-600 mt-1" /> Application reviewed by ST Staff</li>
                  <li className="flex items-start gap-2"><CheckCircle className="h-4 w-4 text-secondary-600 mt-1" /> Upon approval, complete payment</li>
                  <li className="flex items-start gap-2"><CheckCircle className="h-4 w-4 text-secondary-600 mt-1" /> Book exam session within 1 year</li>
                  <li className="flex items-start gap-2"><CheckCircle className="h-4 w-4 text-secondary-600 mt-1" /> Pass written exam, then proceed to interview</li>
                  <li className="flex items-start gap-2"><CheckCircle className="h-4 w-4 text-secondary-600 mt-1" /> Receive digital certificate with QR code</li>
                </ul>
              </AccordionContent>
            </AccordionItem>

            <AccordionItem value="documents" className="bg-white border rounded-lg px-6">
              <AccordionTrigger className="font-heading font-semibold">
                <div className="flex items-center gap-3">
                  <FileText className="h-5 w-5 text-primary-900" />
                  Required Documents
                </div>
              </AccordionTrigger>
              <AccordionContent className="text-neutral-600 pb-4">
                <ul className="space-y-2">
                  <li className="flex items-start gap-2"><CheckCircle className="h-4 w-4 text-secondary-600 mt-1" /> Passport-sized photo (recent)</li>
                  <li className="flex items-start gap-2"><CheckCircle className="h-4 w-4 text-secondary-600 mt-1" /> IC / Passport copy</li>
                  <li className="flex items-start gap-2"><CheckCircle className="h-4 w-4 text-secondary-600 mt-1" /> Degree / Diploma Certificate (PDF/JPG/PNG, max 5MB)</li>
                  <li className="flex items-start gap-2"><CheckCircle className="h-4 w-4 text-secondary-600 mt-1" /> Professional Certificates (if applicable)</li>
                  <li className="flex items-start gap-2"><CheckCircle className="h-4 w-4 text-secondary-600 mt-1" /> Experience Letters / Employment Proof</li>
                  <li className="flex items-start gap-2"><CheckCircle className="h-4 w-4 text-secondary-600 mt-1" /> Previous Competency Certificates (if any)</li>
                </ul>
              </AccordionContent>
            </AccordionItem>

            <AccordionItem value="certificates" className="bg-white border rounded-lg px-6">
              <AccordionTrigger className="font-heading font-semibold">
                <div className="flex items-center gap-3">
                  <Award className="h-5 w-5 text-primary-900" />
                  Certificates & Verification
                </div>
              </AccordionTrigger>
              <AccordionContent className="text-neutral-600 pb-4">
                <ul className="space-y-2">
                  <li className="flex items-start gap-2"><CheckCircle className="h-4 w-4 text-secondary-600 mt-1" /> Digital certificates with embedded QR code</li>
                  <li className="flex items-start gap-2"><CheckCircle className="h-4 w-4 text-secondary-600 mt-1" /> Valid for 12 months from issue date</li>
                  <li className="flex items-start gap-2"><CheckCircle className="h-4 w-4 text-secondary-600 mt-1" /> Renew 2 months before expiry</li>
                  <li className="flex items-start gap-2"><CheckCircle className="h-4 w-4 text-secondary-600 mt-1" /> Public verification via certificate number lookup</li>
                  <li className="flex items-start gap-2"><CheckCircle className="h-4 w-4 text-secondary-600 mt-1" /> Status types: Valid, Expired, Suspended, Cancelled</li>
                </ul>
              </AccordionContent>
            </AccordionItem>

            <AccordionItem value="reschedule" className="bg-white border rounded-lg px-6">
              <AccordionTrigger className="font-heading font-semibold">
                <div className="flex items-center gap-3">
                  <Calendar className="h-5 w-5 text-primary-900" />
                  Rescheduling Policy
                </div>
              </AccordionTrigger>
              <AccordionContent className="text-neutral-600 pb-4">
                <ul className="space-y-2">
                  <li className="flex items-start gap-2"><CheckCircle className="h-4 w-4 text-secondary-600 mt-1" /> Submit reschedule request with valid reason</li>
                  <li className="flex items-start gap-2"><CheckCircle className="h-4 w-4 text-secondary-600 mt-1" /> Upload supporting documents</li>
                  <li className="flex items-start gap-2"><CheckCircle className="h-4 w-4 text-secondary-600 mt-1" /> Wait for staff approval</li>
                  <li className="flex items-start gap-2"><CheckCircle className="h-4 w-4 text-secondary-600 mt-1" /> Select new session after approval</li>
                </ul>
              </AccordionContent>
            </AccordionItem>
          </Accordion>
        </div>
      </section>

      {/* Accredited Institutions */}
      <section className="py-20" id="institutions">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center mb-12">
            <p className="overline text-primary-900 mb-2">TRAINING PROVIDERS</p>
            <h2 className="heading-section text-neutral-900">Accredited Institutions</h2>
          </div>

          <div className="grid md:grid-cols-2 gap-6">
            {accreditedInstitutions.map((inst, i) => (
              <Card key={i} className="dashboard-card">
                <CardContent className="p-6">
                  <div className="flex items-start gap-4">
                    <div className="w-12 h-12 bg-secondary-100 rounded-lg flex items-center justify-center flex-shrink-0">
                      <Building2 className="h-6 w-6 text-secondary-700" />
                    </div>
                    <div>
                      <h3 className="font-heading font-semibold text-lg mb-2">{inst.name}</h3>
                      <div className="space-y-1 text-sm text-neutral-600">
                        <p className="flex items-center gap-2"><Phone className="h-4 w-4" /> {inst.phone}</p>
                        <p className="flex items-center gap-2"><MapPin className="h-4 w-4" /> {inst.location}</p>
                      </div>
                    </div>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>

          <div className="mt-8 text-center">
            <p className="text-neutral-600 mb-4">Interested in becoming an accredited institution?</p>
            <Link to="/institution/register">
              <Button variant="outline" data-testid="apply-accreditation-btn">Apply for Accreditation</Button>
            </Link>
          </div>
        </div>
      </section>

      {/* Verify Certificate CTA */}
      <section className="py-20 bg-primary-900">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 text-center">
          <QrCode className="h-16 w-16 text-primary-300 mx-auto mb-6" />
          <h2 className="heading-section text-white mb-4">Verify a Certificate</h2>
          <p className="text-lg text-white/80 mb-8 max-w-2xl mx-auto">
            Scan the QR code on any certificate or enter the certificate number to verify its authenticity. 
            No login required.
          </p>
          <Link to="/verify">
            <Button size="lg" className="bg-white text-primary-900 hover:bg-neutral-100" data-testid="cta-verify-btn">
              <FileSearch className="mr-2 h-5 w-5" />
              Verify Certificate Now
            </Button>
          </Link>
        </div>
      </section>

      {/* Contact Section */}
      <section className="py-20 bg-neutral-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="grid md:grid-cols-2 gap-12">
            <div>
              <p className="overline text-primary-900 mb-2">CONTACT US</p>
              <h2 className="heading-section text-neutral-900 mb-6">Get in Touch</h2>
              <p className="text-neutral-600 mb-8">
                Have questions about the certification process? Our support team is here to help.
              </p>
              <div className="space-y-4">
                <div className="flex items-start gap-4">
                  <div className="w-10 h-10 bg-primary-100 rounded-lg flex items-center justify-center flex-shrink-0">
                    <MapPin className="h-5 w-5 text-primary-900" />
                  </div>
                  <div>
                    <p className="font-semibold">Address</p>
                    <p className="text-neutral-600 text-sm">No. 12, Jalan Tun Hussein, Precinct 2, 62100 Putrajaya, Malaysia</p>
                  </div>
                </div>
                <div className="flex items-start gap-4">
                  <div className="w-10 h-10 bg-primary-100 rounded-lg flex items-center justify-center flex-shrink-0">
                    <Phone className="h-5 w-5 text-primary-900" />
                  </div>
                  <div>
                    <p className="font-semibold">Phone</p>
                    <p className="text-neutral-600 text-sm">+603-8870 8500</p>
                  </div>
                </div>
                <div className="flex items-start gap-4">
                  <div className="w-10 h-10 bg-primary-100 rounded-lg flex items-center justify-center flex-shrink-0">
                    <Mail className="h-5 w-5 text-primary-900" />
                  </div>
                  <div>
                    <p className="font-semibold">Email</p>
                    <p className="text-neutral-600 text-sm">info@st.gov.my</p>
                  </div>
                </div>
                <div className="flex items-start gap-4">
                  <div className="w-10 h-10 bg-primary-100 rounded-lg flex items-center justify-center flex-shrink-0">
                    <Clock className="h-5 w-5 text-primary-900" />
                  </div>
                  <div>
                    <p className="font-semibold">Office Hours</p>
                    <p className="text-neutral-600 text-sm">Monday - Friday: 8:00 AM - 5:00 PM</p>
                  </div>
                </div>
              </div>
            </div>

            <Card className="dashboard-card">
              <CardHeader>
                <CardTitle className="font-heading">Send us a Message</CardTitle>
                <CardDescription>We'll get back to you within 24 hours</CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="text-sm font-medium">First Name</label>
                    <input className="w-full mt-1.5 px-3 py-2 border rounded-md" placeholder="John" />
                  </div>
                  <div>
                    <label className="text-sm font-medium">Last Name</label>
                    <input className="w-full mt-1.5 px-3 py-2 border rounded-md" placeholder="Doe" />
                  </div>
                </div>
                <div>
                  <label className="text-sm font-medium">Email</label>
                  <input className="w-full mt-1.5 px-3 py-2 border rounded-md" type="email" placeholder="your@email.com" />
                </div>
                <div>
                  <label className="text-sm font-medium">Message</label>
                  <textarea className="w-full mt-1.5 px-3 py-2 border rounded-md" rows="4" placeholder="How can we help you?"></textarea>
                </div>
                <Button className="w-full bg-primary-900 hover:bg-primary-800">Send Message</Button>
              </CardContent>
            </Card>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="bg-neutral-900 text-white py-12">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="grid md:grid-cols-4 gap-8 mb-8">
            <div>
              <div className="flex items-center gap-3 mb-4">
                <div className="w-10 h-10 bg-white rounded-lg flex items-center justify-center">
                  <span className="text-primary-900 font-heading font-bold text-lg">ST</span>
                </div>
                <div>
                  <p className="font-heading font-bold text-sm">Suruhanjaya Tenaga</p>
                  <p className="text-xs text-neutral-400">Energy Commission</p>
                </div>
              </div>
              <p className="text-sm text-neutral-400">
                Regulating the energy industry in Malaysia for safety and sustainability.
              </p>
            </div>
            <div>
              <p className="font-semibold mb-4">Quick Links</p>
              <ul className="space-y-2 text-sm text-neutral-400">
                <li><Link to="/login" className="hover:text-white">Sign In</Link></li>
                <li><Link to="/register" className="hover:text-white">Register</Link></li>
                <li><Link to="/verify" className="hover:text-white">Verify Certificate</Link></li>
              </ul>
            </div>
            <div>
              <p className="font-semibold mb-4">Resources</p>
              <ul className="space-y-2 text-sm text-neutral-400">
                <li><a href="#guidelines" className="hover:text-white">Guidelines</a></li>
                <li><a href="#fees" className="hover:text-white">Fees</a></li>
                <li><a href="#institutions" className="hover:text-white">Accredited Institutions</a></li>
              </ul>
            </div>
            <div>
              <p className="font-semibold mb-4">Legal</p>
              <ul className="space-y-2 text-sm text-neutral-400">
                <li><Link to="/privacy" className="hover:text-white">Privacy Policy</Link></li>
                <li><Link to="/terms" className="hover:text-white">Terms of Service</Link></li>
              </ul>
            </div>
          </div>
          <div className="border-t border-neutral-800 pt-8 text-center text-sm text-neutral-500">
            <p>&copy; {new Date().getFullYear()} Suruhanjaya Tenaga (Energy Commission). All rights reserved.</p>
          </div>
        </div>
      </footer>
    </div>
  );
};

export default Home;
